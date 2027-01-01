#!/usr/bin/env bash
#
# Missu installer — bootstrap stage
# Supported targets: Ubuntu, WSL2 (Ubuntu), Termux.
#
# Installs prerequisites, configures Missu, and initializes its encrypted
# PrivateStore. Existing vault data is never backed up or silently discarded.

set -Eeuo pipefail
IFS=$'\n\t'

readonly SCRIPT_VERSION="0.8.0"
readonly REQUIRED_AGE_VERSION="1.3.1"
REMOTE_DIVERGED="false"
AGE_BIN=""
AGE_KEYGEN_BIN=""
readonly REPOSITORY_URL="https://github.com/Contary925/Missu.git"
readonly SYNC_RAW_URL="https://raw.githubusercontent.com/Contary925/Missu/main/private_store/sync.py"
readonly REPOSITORY_DIR="Missu"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
readonly TARGET_DIR="$SCRIPT_DIR/$REPOSITORY_DIR"

RED=$'\033[0;31m'
GREEN=$'\033[0;32m'
YELLOW=$'\033[0;33m'
BLUE=$'\033[0;34m'
RESET=$'\033[0m'

log()  { printf '%s[INFO]%s %s\n' "$BLUE" "$RESET" "$*"; }
ok()   { printf '%s[ OK ]%s %s\n' "$GREEN" "$RESET" "$*"; }
warn() { printf '%s[WARN]%s %s\n' "$YELLOW" "$RESET" "$*"; }
die()  { printf '%s[FAIL]%s %s\n' "$RED" "$RESET" "$*" >&2; exit 1; }

on_error() {
    local code=$?
    printf '\n%s[FAIL]%s Installer stopped at line %s (exit code %s).\n' \
        "$RED" "$RESET" "${BASH_LINENO[0]:-?}" "$code" >&2
    exit "$code"
}
trap on_error ERR

have() { command -v "$1" >/dev/null 2>&1; }

detect_platform() {
    if [[ -n "${TERMUX_VERSION:-}" || "${PREFIX:-}" == *com.termux* ]]; then
        PLATFORM="termux"
        return
    fi

    [[ -r /etc/os-release ]] || die "Cannot identify this Linux distribution."
    # shellcheck disable=SC1091
    . /etc/os-release

    case "${ID:-}" in
        ubuntu) PLATFORM="ubuntu" ;;
        *)
            if grep -qi microsoft /proc/version 2>/dev/null; then
                warn "WSL detected, but the distribution is not Ubuntu (${ID:-unknown})."
            fi
            die "Unsupported distribution: ${PRETTY_NAME:-${ID:-unknown}}. Ubuntu and Termux are supported."
            ;;
    esac

    if grep -qi microsoft /proc/version 2>/dev/null || [[ -n "${WSL_DISTRO_NAME:-}" ]]; then
        PLATFORM="wsl2"
    fi
}

check_privileges() {
    case "$PLATFORM" in
        ubuntu|wsl2)
            if (( EUID == 0 )); then
                die "Do not run the installer as root. Run it as your normal user; sudo will be requested only for package installation."
            fi
            have sudo || die "'sudo' is required to install system packages."
            sudo -v
            ;;
        termux)
            if (( EUID == 0 )); then
                die "Do not run the installer as root in Termux."
            fi
            ;;
    esac
}

install_ubuntu_packages() {
    log "Updating apt package indexes..."
    sudo apt-get update

    log "Installing system prerequisites..."
    sudo apt-get install -y \
        ca-certificates curl git ffmpeg age openssh-client \
        build-essential pkg-config python3 python3-venv

    have git || die "Git installation failed."
    have ffmpeg || die "FFmpeg installation failed."
    have curl || die "curl installation failed."
}

install_termux_packages() {
    have pkg || die "Termux package manager (pkg) was not found."

    log "Updating Termux package indexes..."
    pkg update -y
    pkg install -y \
        ca-certificates curl git ffmpeg python openssh \
        clang make pkg-config golang

    have git || die "Git installation failed."
    have ffmpeg || die "FFmpeg installation failed."
    have python3 || die "Python 3 installation failed."
    have curl || die "curl installation failed."
}

configure_local_bin_path() {
    local profile path_line='export PATH="$HOME/.local/bin:$PATH"'

    mkdir -p "$HOME/.local/bin"
    export PATH="$HOME/.local/bin:$PATH"
    hash -r

    # .profile covers login shells; .bashrc covers interactive non-login
    # shells commonly used by WSL terminals. The installer also exports PATH
    # in its own process, so these edits are not needed for the current run.
    for profile in "$HOME/.profile" "$HOME/.bashrc"; do
        if ! grep -Fqx "$path_line" "$profile" 2>/dev/null; then
            {
                printf '\n# Added by the Missu installer\n'
                printf '%s\n' "$path_line"
            } >> "$profile"
            log "Added ~/.local/bin to PATH in ${profile/#$HOME/~}"
        fi
    done
}

version_ge() {
    [[ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n 1)" == "$2" ]]
}

age_version() {
    local output
    [[ -n "$AGE_BIN" && -x "$AGE_BIN" ]] || return 1
    output="$("$AGE_BIN" --version 2>/dev/null | head -n 1 || true)"
    output="${output#v}"
    printf '%s' "$output"
}

age_has_pq_support() {
    local test_dir test_identity test_recipient test_cipher test_plain test_expected
    test_dir="$(mktemp -d "${TMPDIR:-/tmp}/missu-age-test.XXXXXX")" || return 1
    test_identity="$test_dir/identity-pq.txt"
    test_cipher="$test_dir/test.age"
    test_plain="$test_dir/plain.txt"
    test_expected="$test_dir/expected.txt"

    # Test the exact age/age-keygen binaries that will be used later. Key
    # generation alone is insufficient: verify a complete PQ encrypt/decrypt
    # round-trip before allowing the installer to create or use a vault.
    if ! "$AGE_KEYGEN_BIN" -pq -o "$test_identity" >/dev/null 2>&1; then
        rm -rf -- "$test_dir"
        return 1
    fi
    test_recipient="$("$AGE_KEYGEN_BIN" -y "$test_identity" 2>/dev/null)" || {
        rm -rf -- "$test_dir"
        return 1
    }
    printf '%s' 'missu-age-pq-self-test' > "$test_expected"
    if ! "$AGE_BIN" -r "$test_recipient" -o "$test_cipher" "$test_expected" >/dev/null 2>&1; then
        rm -rf -- "$test_dir"
        return 1
    fi
    if ! "$AGE_BIN" -d -i "$test_identity" -o "$test_plain" "$test_cipher" >/dev/null 2>&1; then
        rm -rf -- "$test_dir"
        return 1
    fi

    local result=0
    cmp -s "$test_expected" "$test_plain" || result=$?
    rm -rf -- "$test_dir"
    return "$result"
}

install_age_from_go() {
    if ! have go; then
        if [[ "$PLATFORM" == "termux" ]]; then
            pkg install -y golang
        else
            log "Installing Go compiler..."
            sudo apt-get install -y golang-go
        fi
    fi

    have go || die "Go is required to build age ${REQUIRED_AGE_VERSION}."

    log "Building age ${REQUIRED_AGE_VERSION} into ~/.local/bin..."
    mkdir -p "$HOME/.local/bin"

    GOBIN="$HOME/.local/bin" CGO_ENABLED=0 \
        go install filippo.io/age/cmd/...@v1.3.1

    [[ -x "$HOME/.local/bin/age" ]] || die "Go build did not produce ~/.local/bin/age."
    [[ -x "$HOME/.local/bin/age-keygen" ]] || die "Go build did not produce ~/.local/bin/age-keygen."

    AGE_BIN="$HOME/.local/bin/age"
    AGE_KEYGEN_BIN="$HOME/.local/bin/age-keygen"
    export PATH="$HOME/.local/bin:$PATH"
    hash -r
}

ensure_age() {
    local version="" candidate_age candidate_keygen

    # Prefer ~/.local/bin (prepended by configure_local_bin_path), but pin the
    # exact resolved executables so later PATH changes cannot silently select
    # an older distro-provided age binary.
    candidate_age="$(command -v age 2>/dev/null || true)"
    candidate_keygen="$(command -v age-keygen 2>/dev/null || true)"
    if [[ -n "$candidate_age" && -x "$candidate_age" && -n "$candidate_keygen" && -x "$candidate_keygen" ]]; then
        AGE_BIN="$(readlink -f -- "$candidate_age" 2>/dev/null || printf '%s' "$candidate_age")"
        AGE_KEYGEN_BIN="$(readlink -f -- "$candidate_keygen" 2>/dev/null || printf '%s' "$candidate_keygen")"
        version="$(age_version || true)"
        if [[ -n "$version" ]] && version_ge "$version" "$REQUIRED_AGE_VERSION" && age_has_pq_support; then
            ok "age $version is installed at $AGE_BIN and passes the post-quantum round-trip test."
            return
        fi
        warn "Found age ${version:-unknown} at $AGE_BIN; age ${REQUIRED_AGE_VERSION}+ with working PQ encryption/decryption is required."
    else
        warn "A complete age/age-keygen installation was not found."
    fi

    install_age_from_go
    [[ -x "$AGE_BIN" && -x "$AGE_KEYGEN_BIN" ]] || die "The required age binaries are missing."

    version="$(age_version)"
    [[ -n "$version" ]] || die "Could not determine the installed age version."
    version_ge "$version" "$REQUIRED_AGE_VERSION" || die "Installed age $version is older than required $REQUIRED_AGE_VERSION."
    age_has_pq_support || die "age $version failed the post-quantum encryption/decryption self-test; refusing to continue."

    ok "Installed age $version at $AGE_BIN; PQ encryption/decryption self-test passed."
}

install_uv() {
    if have uv; then
        ok "uv is already installed: $(uv --version)"
        return
    fi

    if [[ "$PLATFORM" == "termux" ]]; then
        if pkg list-all 2>/dev/null | grep -qE '^uv/'; then
            log "Installing uv from Termux repositories..."
            pkg install -y uv
            have uv && { ok "Installed $(uv --version)"; return; }
        fi
        die "uv is not available in the configured Termux repositories. We will handle the Termux-specific uv installation separately rather than use an unverified installer."
    fi

    have curl || die "curl is required to install uv."
    log "Installing uv for the current user..."
    # The official installer writes into the user's home directory.
    curl -LsSf https://astral.sh/uv/install.sh | sh

    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
    have uv || die "uv installation did not complete. Check the installer output and PATH."
    ok "Installed $(uv --version)"
}


check_python() {
    if have python3; then
        local version
        version="$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:3])))')"
        ok "System Python: $version"
    else
        warn "Python executable not found yet; uv can install the required Python runtime."
    fi

    log "Ensuring Python 3.13 is available through uv..."
    uv python install 3.13
    uv python find 3.13 >/dev/null
    ok "Python 3.13 is available."
}


verify_repository() {
    local repo_dir="$1"
    local remote_url

    [[ -d "$repo_dir/.git" ]] || die "Target exists but is not a Git repository: $repo_dir"

    remote_url="$(git -C "$repo_dir" remote get-url origin 2>/dev/null || true)"
    case "$remote_url" in
        https://github.com/*/Missu|https://github.com/*/Missu.git|git@github.com:*/Missu.git|ssh://git@github.com/*/Missu.git) ;;
        *) die "The existing repository has an unexpected origin: ${remote_url:-<none>}. Refusing to modify it." ;;
    esac

    [[ -f "$repo_dir/pyproject.toml" ]] || die "Repository is missing pyproject.toml."
    [[ -f "$repo_dir/uv.lock" ]] || die "Repository is missing uv.lock."
    [[ -f "$repo_dir/main.py" ]] || die "Repository is missing main.py."
    [[ -d "$repo_dir/private_store" ]] || die "Repository is missing private_store/."

    ok "Repository structure verified."
}

clone_repository() {
    if [[ -e "$TARGET_DIR" ]]; then
        if [[ -d "$TARGET_DIR/.git" ]]; then
            log "Found an existing Missu checkout; validating it without pulling or overwriting files."
            verify_repository "$TARGET_DIR"
            return
        fi

        if [[ -d "$TARGET_DIR" ]] && [[ -z "$(find "$TARGET_DIR" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
            rmdir "$TARGET_DIR"
        else
            die "Target path already exists and is not an empty directory: $TARGET_DIR. Move it or choose another location."
        fi
    fi

    log "Cloning Missu into: $TARGET_DIR"
    git clone "$REPOSITORY_URL" "$TARGET_DIR"
    verify_repository "$TARGET_DIR"
}

install_project_dependencies() {
    log "Synchronizing Python dependencies from uv.lock..."
    (
        cd "$TARGET_DIR"
        uv sync --frozen --python 3.13
    )

    log "Checking key Python imports..."
    (
        cd "$TARGET_DIR"
        uv run --frozen --python 3.13 python3 -c '
import discord
import nacl
import openai
import yt_dlp
import sqlcipher3
from ytmusicapi import YTMusic
from dotenv import load_dotenv
connection = sqlcipher3.connect(":memory:")
cipher_version = connection.execute("PRAGMA cipher_version").fetchone()
connection.close()
if not cipher_version or not cipher_version[0]:
    raise RuntimeError("SQLCipher support is unavailable")
print("discord.py:", discord.__version__)
print("PyNaCl:", nacl.__version__)
print("OpenAI SDK:", openai.__version__)
print("yt-dlp:", yt_dlp.version.__version__)
print("ytmusicapi:", "import OK")
print("SQLCipher:", cipher_version[0])
print("Core imports: OK")
'
    )

    ok "Python environment is ready."
}


# Stage 3: application configuration.
ENV_FILE=""
OWNER_FILE=""
PROJECT_DIR=""
CONFIG_MODE="keep"

read_env_value() {
    local key="$1"
    local line value

    [[ -f "$ENV_FILE" ]] || { printf ''; return; }

    line="$(grep -m 1 -E "^${key}=" "$ENV_FILE" 2>/dev/null || true)"
    value="${line#*=}"

    if [[ "$value" == \"* && ${#value} -ge 2 ]]; then
        value="${value:1:${#value}-2}"
    elif [[ "$value" == \'* && ${#value} -ge 2 ]]; then
        value="${value:1:${#value}-2}"
    fi

    printf '%s' "$value"
}

read_owner_id() {
    local value=""

    if [[ -f "$OWNER_FILE" ]]; then
        value="$(
            sed -nE \
                's/^[[:space:]]*OWNER_ID[[:space:]]*=[[:space:]]*([0-9]+).*$/\1/p' \
                "$OWNER_FILE" | head -n 1
        )"
    fi

    printf '%s' "$value"
}

show_config_status() {
    local discord_token openrouter_key premium_openrouter_key genius_token youtube_api_key age_path database_key owner_id

    discord_token="$(read_env_value DISCORD_TOKEN)"
    openrouter_key="$(read_env_value OPENROUTER_API_KEY)"
    premium_openrouter_key="$(read_env_value PREMIUM_OPENROUTER_API_KEY)"
    genius_token="$(read_env_value GENIUS_ACCESS_TOKEN)"
    youtube_api_key="$(read_env_value YOUTUBE_API_KEY)"
    age_path="$(read_env_value AGE_IDENTITY_PATH)"
    database_key="$(read_env_value DATABASE_KEY)"
    owner_id="$(read_owner_id)"

    printf '\nConfiguration status:\n'
    [[ -n "$discord_token" ]] && printf '  DISCORD_TOKEN:      [CONFIGURED]\n' || printf '  DISCORD_TOKEN:      [NOT CONFIGURED]\n'
    [[ -n "$openrouter_key" ]] && printf '  OPENROUTER_API_KEY: [CONFIGURED]\n' || printf '  OPENROUTER_API_KEY: [NOT CONFIGURED]\n'
    [[ -n "$premium_openrouter_key" ]] && printf '  PREMIUM_OPENROUTER_API_KEY: [CONFIGURED]\n' || printf '  PREMIUM_OPENROUTER_API_KEY: [NOT CONFIGURED] (optional; Deep AI falls back to OPENROUTER_API_KEY)\n'
    [[ -n "$genius_token" ]] && printf '  GENIUS_ACCESS_TOKEN:       [CONFIGURED]\n' || printf '  GENIUS_ACCESS_TOKEN:       [NOT CONFIGURED] (optional)\n'
    [[ -n "$youtube_api_key" ]] && printf '  YOUTUBE_API_KEY:           [CONFIGURED]\n' || printf '  YOUTUBE_API_KEY:           [NOT CONFIGURED]\n'
    [[ -n "$age_path" ]] && printf '  AGE_IDENTITY_PATH:  [CONFIGURED]\n' || printf '  AGE_IDENTITY_PATH:  [NOT CONFIGURED]\n'
    [[ "$database_key" =~ ^[0-9a-fA-F]{64}$ ]] && printf '  DATABASE_KEY:       [CONFIGURED]\n' || printf '  DATABASE_KEY:       [NOT CONFIGURED]\n'
    [[ "$owner_id" =~ ^[0-9]{15,22}$ ]] && printf '  OWNER_ID:           [CONFIGURED]\n' || printf '  OWNER_ID:           [NOT CONFIGURED]\n'
}

read_secret_masked() {
    # Read one character at a time so the terminal can show masking stars
    # without ever echoing the actual token.
    local char=""
    REPLY=""
    while true; do
        char=""
        IFS= read -r -s -n 1 char || {
            printf '\n' >&2
            return 1
        }
        [[ -z "$char" ]] && break  # Enter
        case "$char" in
            $'\177'|$'\b')
                if [[ -n "$REPLY" ]]; then
                    REPLY="${REPLY%?}"
                    printf '\b \b'
                fi
                ;;
            $'\025') # Ctrl+U: clear the current input
                while [[ -n "$REPLY" ]]; do
                    REPLY="${REPLY%?}"
                    printf '\b \b'
                done
                ;;
            *)
                REPLY+="$char"
                printf '*'
                ;;
        esac
    done
    printf '\n'
}

prompt_secret() {
    local label="$1"
    local current="$2"
    local required="$3"
    local value=""

    if [[ -n "$current" && "$CONFIG_MODE" == "keep" ]]; then
        REPLY="$current"
        return
    fi

    while true; do
        if [[ -n "$current" ]]; then
            printf '%s is already configured. Enter a new value, or press Enter to keep it: ' "$label"
        elif [[ "$required" == "yes" ]]; then
            printf 'Enter %s (* = hidden): ' "$label"
        else
            printf 'Enter %s (optional; press Enter to skip; * = hidden): ' "$label"
        fi

        read_secret_masked || die "Could not read $label from the terminal."
        value="$REPLY"

        if [[ -z "$value" ]]; then
            if [[ -n "$current" ]]; then
                REPLY="$current"
                return
            fi
            if [[ "$required" == "no" ]]; then
                REPLY=""
                return
            fi
            warn "$label is required."
            continue
        fi

        if [[ "$value" == "-" && "$required" == "no" ]]; then
            REPLY=""
            return
        fi

        if [[ "$value" == *$'\n'* || "$value" == *$'\r'* ]]; then
            warn "$label must not contain line breaks."
            continue
        fi

        REPLY="$value"
        return
    done
}

prompt_owner_id() {
    local current="$1"
    local value=""

    if [[ -n "$current" && "$CONFIG_MODE" == "keep" ]]; then
        REPLY="$current"
        return
    fi

    while true; do
        if [[ -n "$current" ]]; then
            printf 'OWNER_ID is already configured. Enter a new Discord user ID, or press Enter to keep it: '
        else
            printf 'Enter your Discord user ID (OWNER_ID): '
        fi

        IFS= read -r value

        if [[ -z "$value" && -n "$current" ]]; then
            value="$current"
        fi

        if [[ "$value" =~ ^[0-9]{15,22}$ ]]; then
            REPLY="$value"
            return
        fi

        warn "OWNER_ID must be a numeric Discord snowflake (15–22 digits)."
    done
}

prompt_identity_path() {
    local current="$1"
    local default_path="$HOME/.config/missu/age/identity-pq.txt"
    local value=""

    if [[ -n "$current" && "$CONFIG_MODE" == "keep" ]]; then
        REPLY="$current"
        return
    fi

    while true; do
        if [[ -n "$current" ]]; then
            printf 'AGE_IDENTITY_PATH is currently %s. Enter a new absolute path, or press Enter to keep it:\n> ' "$current"
        else
            printf 'Path for the age identity [%s]:\n> ' "$default_path"
        fi

        IFS= read -r value

        if [[ -z "$value" ]]; then
            value="${current:-$default_path}"
        fi

        if [[ "$value" == /* ]]; then
            REPLY="$value"
            return
        fi

        warn "Please enter an absolute path."
    done
}

write_env_file() {
    local discord_token="$1"
    local openrouter_key="$2"
    local premium_openrouter_key="$3"
    local genius_token="$4"
    local youtube_api_key="$5"
    local age_path="$6"
    local temp_file

    if [[ -L "$ENV_FILE" ]]; then
        die ".env is a symbolic link. Refusing to replace it."
    fi
    if [[ -e "$ENV_FILE" && ! -f "$ENV_FILE" ]]; then
        die ".env exists but is not a regular file."
    fi

    umask 077
    temp_file="$(mktemp "$PROJECT_DIR/.env.tmp.XXXXXX")"

    if [[ -f "$ENV_FILE" ]]; then
        awk '
            index($0, "=") > 0 {
                key = substr($0, 1, index($0, "=") - 1)
                if (key == "DISCORD_TOKEN" ||
                    key == "OPENROUTER_API_KEY" ||
                    key == "PREMIUM_OPENROUTER_API_KEY" ||
                    key == "GENIUS_ACCESS_TOKEN" ||
                    key == "YOUTUBE_API_KEY" ||
                    key == "AGE_IDENTITY_PATH") next
            }
            { print }
        ' "$ENV_FILE" > "$temp_file"
    fi

    {
        printf 'DISCORD_TOKEN=%s\n' "$discord_token"
        printf 'OPENROUTER_API_KEY=%s\n' "$openrouter_key"
        [[ -n "$premium_openrouter_key" ]] && printf 'PREMIUM_OPENROUTER_API_KEY=%s\n' "$premium_openrouter_key"
        [[ -n "$genius_token" ]] && printf 'GENIUS_ACCESS_TOKEN=%s\n' "$genius_token"
        printf 'YOUTUBE_API_KEY=%s\n' "$youtube_api_key"
        printf 'AGE_IDENTITY_PATH=%s\n' "$age_path"
    } >> "$temp_file"

    chmod 600 "$temp_file"
    mv -f -- "$temp_file" "$ENV_FILE"
    chmod 600 "$ENV_FILE"
}

write_owner_file() {
    local owner_id="$1"
    local temp_file

    if [[ -L "$OWNER_FILE" ]]; then
        die "shared/ID.py is a symbolic link. Refusing to replace it."
    fi
    if [[ -e "$OWNER_FILE" && ! -f "$OWNER_FILE" ]]; then
        die "shared/ID.py exists but is not a regular file."
    fi

    mkdir -p "$(dirname "$OWNER_FILE")"
    umask 077
    temp_file="$(mktemp "$(dirname "$OWNER_FILE")/.ID.py.tmp.XXXXXX")"

    if [[ -f "$OWNER_FILE" ]]; then
        awk -v id="$owner_id" '
            /^[[:space:]]*OWNER_ID[[:space:]]*=/ {
                if (!written) {
                    print "OWNER_ID = " id
                    written = 1
                }
                next
            }
            { print }
            END {
                if (!written) print "OWNER_ID = " id
            }
        ' "$OWNER_FILE" > "$temp_file"
    else
        printf 'OWNER_ID = %s\n' "$owner_id" > "$temp_file"
    fi

    chmod 600 "$temp_file"
    mv -f -- "$temp_file" "$OWNER_FILE"
    chmod 600 "$OWNER_FILE"
}

configure_application() {
    local discord_token openrouter_key premium_openrouter_key genius_token youtube_api_key age_path owner_id
    PROJECT_DIR="$TARGET_DIR"
    ENV_FILE="$PROJECT_DIR/.env"
    OWNER_FILE="$PROJECT_DIR/shared/ID.py"

    [[ -d "$PROJECT_DIR/shared" ]] || die "Repository is missing shared/."

    printf '\n%sMissu configuration%s\n' "$BLUE" "$RESET"
    show_config_status

    if [[ -e "$ENV_FILE" || -e "$OWNER_FILE" ]]; then
        printf '\nExisting configuration detected.\n'
        printf '[K]eep configured values and fill missing fields\n'
        printf '[U]pdate values (press Enter on a field to keep its current value)\n'
        printf '[E]xit without changing configuration\n'
        while true; do
            printf 'Choose K/U/E: '
            IFS= read -r choice
            case "${choice,,}" in
                k) CONFIG_MODE="keep"; break ;;
                u) CONFIG_MODE="update"; break ;;
                e) log "Configuration skipped by user."; return ;;
                *) warn "Please choose K, U, or E." ;;
            esac
        done
    fi

    discord_token="$(read_env_value DISCORD_TOKEN)"
    openrouter_key="$(read_env_value OPENROUTER_API_KEY)"
    premium_openrouter_key="$(read_env_value PREMIUM_OPENROUTER_API_KEY)"
    genius_token="$(read_env_value GENIUS_ACCESS_TOKEN)"
    youtube_api_key="$(read_env_value YOUTUBE_API_KEY)"
    age_path="$(read_env_value AGE_IDENTITY_PATH)"
    owner_id="$(read_owner_id)"

    printf '\nDiscord bot token (required)\n'
    printf '  Used to authenticate Missu with Discord and connect it to your bot account.\n'
    printf '  Get it from: https://discord.com/developers/applications\n'
    printf '  Open your application → Bot → Reset Token / View Token. Keep it private.\n'
    prompt_secret "DISCORD_TOKEN" "$discord_token" yes
    discord_token="$REPLY"

    printf '\nOpenRouter API key (required)\n'
    printf '  Used by Missu to access the configured AI models through OpenRouter.\n'
    printf '  Create a key at: https://openrouter.ai/keys\n'
    printf '  API usage may require an account balance or an available free model. Keep the key private.\n'
    prompt_secret "OPENROUTER_API_KEY" "$openrouter_key" yes
    openrouter_key="$REPLY"

    printf '\nPremium OpenRouter API key (optional)\n'
    printf '  Used by Deep AI (DeepSeek with web search), separately from the regular AI key.\n'
    printf '  A separate key lets you keep Deep AI usage, balance, and spending limits separate.\n'
    printf '  Create a key at: https://openrouter.ai/keys\n'
    printf '  If omitted, Deep AI remains available and automatically uses OPENROUTER_API_KEY instead.\n'
    printf '  Press Enter to skip; use - to remove a previously saved premium key.\n'
    prompt_secret "PREMIUM_OPENROUTER_API_KEY" "$premium_openrouter_key" no
    premium_openrouter_key="$REPLY"

    printf '\nGenius API access token (optional)\n'
    printf '  Used by the uwu lyrics feature to search for song lyrics on Genius.\n'
    printf '  Create an API client / access token at: https://genius.com/api-clients\n'
    printf '  Press Enter to skip; the Genius-dependent lyrics lookup will be unavailable.\n'
    prompt_secret "GENIUS_ACCESS_TOKEN" "$genius_token" no
    genius_token="$REPLY"

    printf '\nYouTube Data API v3 key (required)\n'
    printf '  Used to retrieve video metadata when building music profiles. Ordinary music playback does not use this key.\n'
    printf '  Enable YouTube Data API v3 and create a key at: https://console.cloud.google.com/apis/credentials\n'
    printf '  Restrict the key to YouTube Data API v3 where possible. Keep it private.\n'
    prompt_secret "YOUTUBE_API_KEY" "$youtube_api_key" yes
    youtube_api_key="$REPLY"

    printf '\nAge identity file path (required)\n'
    printf '  This is the private key file used to decrypt Missu private data.\n'
    printf '  The installer will create it securely during stage 4; you only choose where to store it.\n'
    prompt_identity_path "$age_path"
    age_path="$REPLY"

    printf '\nDiscord owner user ID (required)\n'
    printf '  Identifies the bot owner for owner-only commands and permissions.\n'
    printf '  In Discord: User Settings → Advanced → enable Developer Mode, then right-click your profile and choose Copy User ID.\n'
    prompt_owner_id "$owner_id"
    owner_id="$REPLY"

    write_env_file "$discord_token" "$openrouter_key" "$premium_openrouter_key" "$genius_token" "$youtube_api_key" "$age_path"
    write_owner_file "$owner_id"

    ok "Application configuration saved."
    show_config_status
    log "The .env file permissions are restricted to the current user (0600)."
    log "Age identity generation and vault initialization are intentionally deferred to stage 4."
}


# Stage 4: initialize the encrypted PrivateStore.
PRIVATE_DIR=""
IDENTITY_PATH=""
RECIPIENTS_FILE=""
VAULT_FILE=""

load_identity_path() {
    local raw
    raw="$(read_env_value AGE_IDENTITY_PATH)"
    [[ -n "$raw" ]] || die "AGE_IDENTITY_PATH is missing. Complete stage 3 first."
    [[ "$raw" == /* ]] || die "AGE_IDENTITY_PATH must be an absolute path."
    IDENTITY_PATH="$raw"
    PRIVATE_DIR="$PROJECT_DIR/private_store"
    RECIPIENTS_FILE="$PRIVATE_DIR/recipients.txt"
    VAULT_FILE="$PRIVATE_DIR/vault.age"
}

validate_identity_and_get_recipient() {
    local identity="$1"
    local recipient
    [[ -f "$identity" && ! -L "$identity" ]] || die "Age identity is not a regular file: $identity"
    [[ -r "$identity" ]] || die "Age identity is not readable: $identity"

    recipient="$("$AGE_KEYGEN_BIN" -y "$identity" 2>/dev/null)" ||
        die "The configured age identity is invalid or cannot be read."
    [[ "$recipient" == age1pq1* ]] ||
        die "The configured identity is not a post-quantum age identity (expected age1pq1...)."
    printf '%s' "$recipient"
}

create_identity_if_missing() {
    local dir tmpdir tmp recipient
    dir="$(dirname "$IDENTITY_PATH")"
    mkdir -p "$dir"
    chmod 700 "$dir"

    if [[ -e "$IDENTITY_PATH" || -L "$IDENTITY_PATH" ]]; then
        [[ ! -L "$IDENTITY_PATH" ]] || die "AGE_IDENTITY_PATH is a symbolic link; refusing to follow it."
        recipient="$(validate_identity_and_get_recipient "$IDENTITY_PATH")"
        chmod 600 "$IDENTITY_PATH"
        ok "Existing post-quantum age identity validated."
        return
    fi

    log "Generating a new post-quantum age identity..."
    umask 077
    # Do not use mktemp for the output file itself: it pre-creates the file,
    # while age-keygen refuses to overwrite an existing output path.
    tmpdir="$(mktemp -d "$dir/.identity-pq.tmp.XXXXXX")"
    tmp="$tmpdir/identity-pq.txt"
    if ! "$AGE_KEYGEN_BIN" -pq -o "$tmp"; then
        rm -rf -- "$tmpdir"
        die "Could not generate a post-quantum age identity."
    fi
    [[ -f "$tmp" && ! -L "$tmp" ]] || {
        rm -rf -- "$tmpdir"
        die "age-keygen did not create the expected identity file."
    }
    chmod 600 "$tmp"
    recipient="$("$AGE_KEYGEN_BIN" -y "$tmp" 2>/dev/null)" || {
        rm -rf -- "$tmpdir"
        die "Generated age identity failed validation."
    }
    [[ "$recipient" == age1pq1* ]] || {
        rm -rf -- "$tmpdir"
        die "Generated identity is not post-quantum."
    }

    # Hard-link installation is atomic and refuses to overwrite a file that
    # may have appeared concurrently.
    if ! ln -- "$tmp" "$IDENTITY_PATH" 2>/dev/null; then
        rm -rf -- "$tmpdir"
        die "Identity path appeared during generation; refusing to overwrite it."
    fi
    rm -rf -- "$tmpdir"
    chmod 600 "$IDENTITY_PATH"
    ok "New post-quantum age identity created."
}

write_recipients_atomically() {
    local recipient="$1" tmp
    if [[ -L "$RECIPIENTS_FILE" ]]; then
        die "recipients.txt is a symbolic link; refusing to replace it."
    fi
    if [[ -e "$RECIPIENTS_FILE" && ! -f "$RECIPIENTS_FILE" ]]; then
        die "recipients.txt exists but is not a regular file."
    fi

    umask 077
    tmp="$(mktemp "$PRIVATE_DIR/.recipients.tmp.XXXXXX")"
    printf '%s\n' "$recipient" > "$tmp"
    chmod 600 "$tmp"
    mv -f -- "$tmp" "$RECIPIENTS_FILE"
    chmod 600 "$RECIPIENTS_FILE"
}

vault_is_valid_for_identity() {
    # Decrypt to a private temporary file; never place plaintext in shell
    # variables or print it to the terminal.
    local plaintext
    plaintext="$(mktemp "$PRIVATE_DIR/.vault-check.XXXXXX")"
    chmod 600 "$plaintext"
    if ! "$AGE_BIN" -d -i "$IDENTITY_PATH" -o "$plaintext" "$VAULT_FILE" >/dev/null 2>&1; then
        rm -f -- "$plaintext"
        return 1
    fi

    if ! (
        cd "$PROJECT_DIR"
        uv run --frozen --python 3.13 python3 - "$plaintext" <<'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
try:
    data = json.loads(p.read_text(encoding="utf-8"))
    required = ("ai_history", "user_memory", "user_notes", "discord_users", "pos_saves")
    assert type(data.get("version")) is int and data["version"] == 1
    assert all(isinstance(data.get(key), dict) for key in required)
except Exception:
    raise SystemExit(1)
PY
    ); then
        rm -f -- "$plaintext"
        return 1
    fi
    rm -f -- "$plaintext"
    return 0
}

initialize_private_store() {
    local recipient existing_recipient answer

    PROJECT_DIR="$TARGET_DIR"
    PRIVATE_DIR="$PROJECT_DIR/private_store"
    [[ -d "$PRIVATE_DIR" ]] || die "private_store/ is missing."
    load_identity_path
    create_identity_if_missing
    recipient="$(validate_identity_and_get_recipient "$IDENTITY_PATH")"

    # Existing recipients are treated as configuration, not blindly trusted.
    existing_recipient=""
    if [[ -e "$RECIPIENTS_FILE" || -L "$RECIPIENTS_FILE" ]]; then
        [[ ! -L "$RECIPIENTS_FILE" && -f "$RECIPIENTS_FILE" ]] ||
            die "recipients.txt is not a regular file."
        existing_recipient="$(grep -E '^age1' "$RECIPIENTS_FILE" | head -n 1 || true)"
    fi

    if [[ -e "$VAULT_FILE" || -L "$VAULT_FILE" ]]; then
        [[ ! -L "$VAULT_FILE" && -f "$VAULT_FILE" ]] ||
            die "vault.age is not a regular file."
        if vault_is_valid_for_identity; then
            if [[ "$existing_recipient" == "$recipient" ]]; then
                chmod 600 "$RECIPIENTS_FILE" "$VAULT_FILE"
                ok "Existing PrivateStore is valid; leaving identity, recipients, and vault unchanged."
                return
            fi
            die "The existing vault decrypts correctly, but recipients.txt does not match this identity. Refusing to discard or rewrite potentially valuable data."
        fi

        printf '\n'
        warn "An existing vault.age cannot be decrypted and validated with the configured identity."
        printf 'This installer will permanently discard that vault and create a new empty one.\n'
        printf 'As agreed, no backup will be made. This cannot be undone.\n'
        printf 'Type RESET to confirm deletion of the existing vault: '
        IFS= read -r answer
        [[ "$answer" == "RESET" ]] || die "Stage 4 cancelled; existing vault was not changed."

        rm -f -- "$VAULT_FILE"
        ok "Unusable existing vault removed (no backup created)."
    fi

    if [[ "$existing_recipient" != "$recipient" ]]; then
        log "Updating recipients.txt to the public recipient derived from this identity."
        write_recipients_atomically "$recipient"
    else
        chmod 600 "$RECIPIENTS_FILE"
    fi

    [[ -s "$RECIPIENTS_FILE" ]] || die "recipients.txt is missing or empty."
    grep -Fqx -- "$recipient" "$RECIPIENTS_FILE" ||
        die "recipients.txt does not contain the recipient for the configured identity."

    log "Creating and validating a fresh empty encrypted vault through Missu's PrivateStore API..."
    (
        cd "$PROJECT_DIR"
        uv run --frozen --python 3.13 python3 - "$IDENTITY_PATH" <<'PY'
import sys
from pathlib import Path
from private_store import PrivateStore

identity = Path(sys.argv[1])
store = PrivateStore(
    vault_path=Path("private_store/vault.age"),
    recipients_path=Path("private_store/recipients.txt"),
    identity_path=identity,
)
try:
    store.acquire_process_lock()
    store.initialize(allow_create=True)
    store.save()
finally:
    store.close()
PY
    )

    [[ -s "$VAULT_FILE" ]] || die "PrivateStore did not create a non-empty vault.age."
    chmod 600 "$VAULT_FILE" "$RECIPIENTS_FILE" "$IDENTITY_PATH"

    # Independent validation via the application's normal initialization path.
    (
        cd "$PROJECT_DIR"
        uv run --frozen --python 3.13 python3 - "$IDENTITY_PATH" <<'PY'
import sys
from pathlib import Path
from private_store import PrivateStore

store = PrivateStore(
    vault_path=Path("private_store/vault.age"),
    recipients_path=Path("private_store/recipients.txt"),
    identity_path=Path(sys.argv[1]),
)
try:
    store.acquire_process_lock()
    store.initialize(allow_create=False)
    data = store.snapshot()
    assert data.get("version") == 1
    assert all(
        isinstance(value, dict)
        for key, value in data.items()
        if key != "version"
    )
    print("PrivateStore schema and empty collections: OK")
finally:
    store.close()
PY
    )

    ok "PrivateStore initialized: identity, recipients, and fresh empty vault validated."
    log "Identity permissions: $(stat -c '%a' "$IDENTITY_PATH" 2>/dev/null || stat -f '%Lp' "$IDENTITY_PATH")"
    log "Vault permissions:    $(stat -c '%a' "$VAULT_FILE" 2>/dev/null || stat -f '%Lp' "$VAULT_FILE")"
}


# Stage 5: configure optional, safe Git synchronization.
write_env_setting() {
    local key="$1" value="$2" tmp
    umask 077
    tmp="$(mktemp "$PROJECT_DIR/.env.stage5.tmp.XXXXXX")"
    if [[ -f "$ENV_FILE" ]]; then
        awk -v key="$key" 'index($0, "=") > 0 { k=substr($0,1,index($0,"=")-1); if (k==key) next } { print }' "$ENV_FILE" > "$tmp"
    fi
    printf '%s=%s\n' "$key" "$value" >> "$tmp"
    chmod 600 "$tmp"
    mv -f -- "$tmp" "$ENV_FILE"
    chmod 600 "$ENV_FILE"
}

ensure_new_file_aware_sync() {
    local sync_file="$PROJECT_DIR/private_store/sync.py"
    local download_file backup_file

    [[ -d "$PROJECT_DIR/private_store" ]] || die "private_store directory is missing."

    # Keep a compatible local copy; otherwise download and validate the
    # published version before replacing anything in the working tree.
    if [[ -f "$sync_file" ]] && python3 - "$sync_file" <<'PYVALIDATE'
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_text(encoding="utf-8")
required = (
    '_git("add", "--all", "--", ".")',
    "def _validate_staged_paths()",
    "def sync_on_shutdown()",
)
if not all(fragment in source for fragment in required):
    raise SystemExit(1)
compile(source, sys.argv[1], "exec")
PYVALIDATE
    then
        ok "New-file-aware private_store/sync.py is already installed."
        return
    fi

    log "Local sync.py is outdated or missing; downloading the published version..."
    download_file="$(mktemp "$PROJECT_DIR/private_store/.sync.py.download.XXXXXX")" \
        || die "Could not create a temporary file for sync.py."

    if ! curl --fail --location --silent --show-error \
        --retry 2 --connect-timeout 10 --max-time 60 \
        "$SYNC_RAW_URL" -o "$download_file"; then
        rm -f -- "$download_file"
        die "Could not download the updated sync.py from GitHub. No local sync.py was replaced."
    fi

    if ! python3 - "$download_file" <<'PYVALIDATE'
from pathlib import Path
import sys

source = Path(sys.argv[1]).read_text(encoding="utf-8")
required = (
    '_git("add", "--all", "--", ".")',
    "def _validate_staged_paths()",
    "def sync_on_shutdown()",
)
missing = [fragment for fragment in required if fragment not in source]
if missing:
    raise SystemExit(
        "Downloaded sync.py does not contain the required safety features: "
        + repr(missing)
    )
compile(source, sys.argv[1], "exec")
PYVALIDATE
    then
        rm -f -- "$download_file"
        die "Downloaded sync.py failed validation. No local sync.py was replaced."
    fi

    chmod 644 "$download_file"

    if [[ -f "$sync_file" ]]; then
        backup_file="$(mktemp "${sync_file}.bak.$(date +%Y%m%d-%H%M%S).XXXXXX")" \
            || { rm -f -- "$download_file"; die "Could not reserve a backup path for sync.py."; }
        if ! cp -p -- "$sync_file" "$backup_file"; then
            rm -f -- "$download_file" "$backup_file"
            die "Could not back up the existing sync.py. It was not replaced."
        fi
        log "Previous sync.py backed up to: ${backup_file##*/}"
    fi

    if ! mv -f -- "$download_file" "$sync_file"; then
        rm -f -- "$download_file"
        die "Could not install the validated sync.py."
    fi

    ok "Downloaded and installed the validated new-file-aware sync.py."
}

apply_git_sync_runtime_support() {
    ensure_new_file_aware_sync
    log "Adding the GIT_SYNC_ENABLED switch to Missu runtime..."
    (
        cd "$PROJECT_DIR"
        python3 - <<'PYCODE'
from pathlib import Path

# Each transformation is idempotent and fails closed if the expected upstream
# source shape changes. This prevents silently producing a half-patched runtime.
updates = {}

sync_source = Path("private_store/sync.py").read_text(encoding="utf-8")
required_sync_fragments = (
    '_git("add", "--all", "--", ".")',
    "def _validate_staged_paths()",
    "def sync_on_shutdown()",
)
missing = [fragment for fragment in required_sync_fragments if fragment not in sync_source]
if missing:
    raise SystemExit(
        "private_store/sync.py is not the required new-file-aware version. "
        "Install the updated sync.py before enabling Git synchronization. "
        f"Missing: {missing}"
    )

def replace_once(path, old, new):
    p = Path(path)
    text = updates.get(path, p.read_text(encoding="utf-8"))
    if new in text:
        updates[path] = text
        return
    if old not in text:
        raise SystemExit(f"Cannot safely patch {path}: expected source fragment not found")
    updates[path] = text.replace(old, new, 1)

replace_once(
    "private_store/sync.py",
    "import subprocess\n",
    "import os\nimport subprocess\n",
)
replace_once(
    "private_store/sync.py",
    'BRANCH = "main"\n',
    """BRANCH = \"main\"\n\n\ndef git_sync_enabled() -> bool:\n    \"\"\"Return whether automatic and manual Git synchronization is enabled.\"\"\"\n    value = os.environ.get(\"GIT_SYNC_ENABLED\", \"true\").strip().lower()\n    return value not in {\"0\", \"false\", \"no\", \"off\", \"disabled\"}\n""",
)
replace_once(
    "main.py",
    "from private_store.sync import sync_on_startup",
    "from private_store.sync import git_sync_enabled, sync_on_startup",
)
replace_once(
    "main.py",
    "    preflight=sync_on_startup,\n",
    "    preflight=sync_on_startup if git_sync_enabled() else None,\n",
)
replace_once(
    "private_store/runtime.py",
    "from .sync import sync_on_shutdown",
    "from .sync import git_sync_enabled, sync_on_shutdown",
)
replace_once(
    "private_store/runtime.py",
    """                        sync_ok = await asyncio.to_thread(\n                            sync_on_shutdown\n                        )\n\n                        if not sync_ok:\n                            raise RuntimeError(\n                                \"GitHub synchronization failed. \"\n                                \"Discord remains connected and the vault lock \"\n                                \"is preserved. Retry shutdown after resolving \"\n                                \"the synchronization problem.\"\n                            )\n""",
    """                        if git_sync_enabled():\n                            sync_ok = await asyncio.to_thread(\n                                sync_on_shutdown\n                            )\n\n                            if not sync_ok:\n                                raise RuntimeError(\n                                    \"GitHub synchronization failed. \"\n                                    \"Discord remains connected and the vault lock \"\n                                    \"is preserved. Retry shutdown after resolving \"\n                                    \"the synchronization problem.\"\n                                )\n                        else:\n                            logger.info(\"Git synchronization disabled; skipping shutdown sync\")\n""",
)
replace_once(
    "auto_git_push.py",
    "from private_store.sync import sync_on_shutdown",
    "from private_store.sync import git_sync_enabled, sync_on_shutdown",
)
replace_once(
    "auto_git_push.py",
    """    if not (is_owner or (admin_allow and is_admin)):\n        return False\n\n    try:\n""",
    """    if not (is_owner or (admin_allow and is_admin)):\n        return False\n\n    if not git_sync_enabled():\n        await message.channel.send(\"Git synchronization is disabled in this installation.\")\n        return False\n\n    try:\n""",
)

# Only write files after every expected upstream fragment has been validated.
for filename, content in updates.items():
    Path(filename).write_text(content, encoding="utf-8")
PYCODE
    ) || die "Could not safely add Git-sync runtime support. No Git authentication changes were made."
    ok "Missu runtime now supports GIT_SYNC_ENABLED=true/false."
}

prompt_git_identity() {
    local name email
    name="$(git -C "$PROJECT_DIR" config user.name || true)"
    email="$(git -C "$PROJECT_DIR" config user.email || true)"

    if [[ -z "$name" ]]; then
        printf 'Git commit author name: '
        IFS= read -r name
        [[ -n "$name" ]] || die "Git author name cannot be empty."
        git -C "$PROJECT_DIR" config user.name "$name"
    else
        printf 'Git commit author name: %s\n' "$name"
    fi

    if [[ -z "$email" ]]; then
        printf 'Git commit author email: '
        IFS= read -r email
        [[ -n "$email" ]] || die "Git author email cannot be empty."
        git -C "$PROJECT_DIR" config user.email "$email"
    else
        printf 'Git commit author email: %s\n' "$email"
    fi
}

ensure_database_key() {
    local database_key generated_key

    database_key="$(read_env_value DATABASE_KEY)"
    if [[ -n "$database_key" ]]; then
        [[ "$database_key" =~ ^[0-9a-fA-F]{64}$ ]] || die "DATABASE_KEY exists but is invalid. Refusing to replace it because an existing SQLCipher database may depend on it."
        ok "SQLCipher DATABASE_KEY is already configured; preserving it."
        return
    fi

    log "Generating a new 256-bit SQLCipher database key..."
    generated_key="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
    [[ "$generated_key" =~ ^[0-9a-fA-F]{64}$ ]] || die "Could not generate a valid SQLCipher database key."

    write_env_setting DATABASE_KEY "$generated_key"
    unset generated_key
    ok "SQLCipher key generated and stored in .env (permissions 0600)."
}

SELECTED_REPO_PATH=""
SELECTED_HTTPS_URL=""
SELECTED_SSH_URL=""
GIT_SYNC_USER_DISABLED="false"

normalize_github_repo_url() {
    local input="$1" path=""
    case "$input" in
        https://github.com/*) path="${input#https://github.com/}" ;;
        git@github.com:*)     path="${input#git@github.com:}" ;;
        ssh://git@github.com/*) path="${input#ssh://git@github.com/}" ;;
        *) return 1 ;;
    esac
    path="${path%/}"
    path="${path%.git}"
    [[ "$path" != */*/* && "$path" == */* ]] || return 1
    local owner="${path%%/*}" repo="${path#*/}"
    [[ "$owner" =~ ^[A-Za-z0-9-]+$ && "$repo" == "Missu" ]] || return 1
    SELECTED_REPO_PATH="$owner/$repo"
    SELECTED_HTTPS_URL="https://github.com/$SELECTED_REPO_PATH.git"
    SELECTED_SSH_URL="git@github.com:$SELECTED_REPO_PATH.git"
}

set_fork_remote() {
    local input
    printf '\nGit remote configuration\n'
    printf 'Enter the HTTPS or SSH URL of YOUR writable GitHub repository named Missu.\n'
    printf 'There is no default repository: the current origin and upstream are never selected automatically.\n'
    printf 'The origin will not be changed until authentication is validated and the push check is understood.\n'
    printf 'Repository URL (required; - = disable): '
    IFS= read -r input

    if [[ "$input" == "-" ]]; then
        GIT_SYNC_USER_DISABLED="true"
        write_env_setting GIT_SYNC_ENABLED false
        warn "Git synchronization disabled. Missu will continue with local encrypted storage."
        return 1
    fi
    if [[ -z "$input" ]]; then
        warn "A repository URL is required; no default repository is provided."
        return 1
    fi
    if ! normalize_github_repo_url "$input"; then
        warn "Unsupported URL. Use https://github.com/OWNER/Missu[.git] or git@github.com:OWNER/Missu.git."
        return 1
    fi
    ok "Repository selected: $SELECTED_REPO_PATH (origin unchanged for now)."
    return 0
}

print_git_diagnostic() {
    local file="$1"
    [[ -s "$file" ]] || { warn "Git returned no diagnostic text."; return 0; }
    # Do not print credential-like values if a Git implementation includes
    # them in an error message. Limit output to keep installer logs readable.
    sed -E \
        -e 's/(password|token|authorization)([=: ]+)[^ ]+/\1\2[REDACTED]/Ig' \
        -e 's#(https?://)[^/@ ]+:[^/@ ]+@#\1[REDACTED]@#g' \
        "$file" | head -n 8 || true
}

git_push_failed_only_due_to_divergence() {
    local file="$1"
    # A non-fast-forward rejection is not an authentication failure. GitHub
    # has accepted the connection and evaluated the update, but the remote
    # branch contains commits absent locally. Do not classify branch
    # protection, permission denied, or generic HTTP failures as divergence.
    # Git may wrap the standard hint across multiple lines, so match the
    # stable first-line fragments independently rather than requiring the
    # complete sentence to occur on one line.
    grep -Eiq \
        '(\[rejected\].*(fetch first|non-fast-forward)|fetch first|non-fast-forward|Updates were rejected because the remote contains work|remote contains work that you do not|tip of your current branch is behind)' \
        "$file"
}

report_remote_divergence() {
    local method="$1"
    REMOTE_DIVERGED="true"
    warn "$method authentication and repository read access succeeded, but the push dry-run was blocked by a non-fast-forward update."
    warn "This is NOT an authentication error: remote main contains commits missing from local main."
    warn "The installer will not pull, merge, rebase, overwrite, or force-push automatically."
    warn "Authentication can be retained; reconcile the branch histories before the first shutdown push."
}

configure_pat_credential_helper() {
    local username token recipient config_dir token_file helper helper_command tmp attempt

    load_identity_path
    recipient="$(validate_identity_and_get_recipient "$IDENTITY_PATH")"
    config_dir="$PROJECT_DIR/.missu"
    [[ ! -L "$config_dir" ]] || die ".missu is a symbolic link; refusing to store credentials there."
    mkdir -p "$config_dir"
    [[ -d "$config_dir" ]] || die ".missu exists but is not a directory."
    chmod 700 "$config_dir"
    token_file="$config_dir/github-pat.age"
    helper="$config_dir/git-credential-missu"
    [[ ! -L "$token_file" && ! -L "$helper" ]] || die "A Git credential path is a symbolic link; refusing to overwrite it."
    if [[ -e "$token_file" && ! -f "$token_file" ]]; then
        die "The encrypted GitHub token path is not a regular file."
    fi
    if [[ -e "$helper" && ! -f "$helper" ]]; then
        die "The Git credential helper path is not a regular file."
    fi
    if ! git -C "$PROJECT_DIR" check-ignore -q .missu/github-pat.age; then
        printf '\n# Local Missu installer credentials\n.missu/\n' >> "$PROJECT_DIR/.git/info/exclude"
    fi

    printf '\n%sHTTPS + Personal Access Token%s\n' "$BLUE" "$RESET"
    printf 'Create a GitHub Fine-grained personal access token:\n'
    printf '  https://github.com/settings/personal-access-tokens/new?name=Missu&contents=write\n'
    printf 'Select only the writable repository configured as origin and grant:\n'
    printf '  Repository permissions → Contents → Read and write\n'
    printf 'The token will be encrypted with this installation’s age identity.\n'
    printf 'It will not be written to .env, Git config, shell history, or plaintext files.\n\n'

    for attempt in 1 2 3; do
        printf 'GitHub username: '
        IFS= read -r username
        if [[ ! "$username" =~ ^[A-Za-z0-9-]+$ ]]; then
            warn "Enter a valid GitHub username (letters, digits, and hyphens only)."
            continue
        fi
        printf 'Fine-grained PAT (hidden): '
        if ! read_secret_masked; then
            warn "Could not read PAT."
            continue
        fi
        token="$REPLY"
        REPLY=""
        if [[ -z "$token" ]]; then
            warn "PAT cannot be empty."
            unset token
            continue
        fi

        umask 077
        tmp="$(mktemp -d "$config_dir/.github-pat.tmp.XXXXXX")"
        if ! printf '%s' "$token" | "$AGE_BIN" -r "$recipient" -o "$tmp/github-pat.age" >/dev/null 2>&1; then
            unset token
            rm -rf -- "$tmp"
            die "Could not encrypt the GitHub token with the installation age identity."
        fi
        unset token
        chmod 600 "$tmp/github-pat.age"
        mv -f -- "$tmp/github-pat.age" "$token_file"
        rmdir "$tmp"
        chmod 600 "$token_file"

        # The helper implements Git's credential-helper protocol. It decrypts
        # the token only into process memory and writes it to Git over stdout.
        python3 - "$IDENTITY_PATH" "$token_file" "$username" "$AGE_BIN" > "$helper" <<'PYHELPER'
import os
import subprocess
import sys

identity, token_file, username, age_bin = sys.argv[1:]
source = r'''#!/usr/bin/env python3
import os
import subprocess
import sys

IDENTITY = __IDENTITY__
TOKEN_FILE = __TOKEN_FILE__
USERNAME = __USERNAME__
AGE_BIN = __AGE_BIN__


def main():
    operation = sys.argv[1] if len(sys.argv) > 1 else ""
    fields = {}
    for line in sys.stdin:
        line = line.rstrip("\n")
        if not line:
            break
        key, sep, value = line.partition("=")
        if sep:
            fields[key] = value

    if operation == "erase":
        # Git may issue "erase" after a failed attempt or a dry-run. Keep the
        # encrypted token; replacement/removal is an explicit installer action.
        return 0

    if operation != "get":
        return 0
    if fields.get("protocol") != "https" or fields.get("host") != "github.com":
        return 0
    if fields.get("username") and fields["username"] != USERNAME:
        return 0
    if not os.path.isfile(TOKEN_FILE):
        return 0

    result = subprocess.run(
        [AGE_BIN, "-d", "-i", IDENTITY, TOKEN_FILE],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if result.returncode != 0 or not result.stdout:
        return 1
    sys.stdout.buffer.write(b"username=" + USERNAME.encode() + b"\n")
    sys.stdout.buffer.write(b"password=" + result.stdout + b"\n\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
source = source.replace("__IDENTITY__", repr(identity))
source = source.replace("__TOKEN_FILE__", repr(token_file))
source = source.replace("__USERNAME__", repr(username))
source = source.replace("__AGE_BIN__", repr(age_bin))
sys.stdout.write(source)
PYHELPER
        chmod 700 "$helper"

        # Validate the exact helper and its absolute age binary before GitHub
        # is contacted. The PAT is captured in memory and never printed.
        if ! python3 - "$helper" "$username" <<'PYHELPERTEST'
import subprocess
import sys

helper, expected_username = sys.argv[1:]
request = (
    "protocol=https\nhost=github.com\n"
    f"username={expected_username}\n\n"
).encode()
try:
    result = subprocess.run(
        [helper, "get"], input=request, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, check=False,
    )
except OSError:
    raise SystemExit(1)
fields = {}
for line in result.stdout.splitlines():
    key, sep, value = line.partition(b"=")
    if sep:
        fields[key.decode("ascii", "replace")] = value
if result.returncode != 0 or fields.get("username", b"").decode("utf-8", "replace") != expected_username or not fields.get("password"):
    raise SystemExit(1)
PYHELPERTEST
        then
            warn "The encrypted PAT or credential helper failed its local decryption test."
            warn "Check the age identity, encrypted token file, and age binary at: $AGE_BIN"
            return 1
        fi
        ok "Credential helper passed its local encrypted-token test using $AGE_BIN."

        # Clear inherited helpers for this repository and use only the
        # age-backed helper installed above.
        git -C "$PROJECT_DIR" config --local --unset-all credential.helper 2>/dev/null || true
        git -C "$PROJECT_DIR" config --local --add credential.helper ""
        printf -v helper_command '!%q' "$helper"
        git -C "$PROJECT_DIR" config --local --add credential.helper "$helper_command"
        git -C "$PROJECT_DIR" config --local credential.interactive false

        local git_error
        git_error="$(mktemp "$config_dir/.git-auth-error.XXXXXX")"
        log "Checking GitHub HTTPS read access..."
        if ! GIT_TERMINAL_PROMPT=0 git -C "$PROJECT_DIR" \
            ls-remote "$SELECTED_HTTPS_URL" HEAD >/dev/null 2>"$git_error"; then
            warn "GitHub HTTPS read-access check failed. Git diagnostic:"
            print_git_diagnostic "$git_error"
            rm -f -- "$git_error"
            if (( attempt < 3 )); then
                printf 'Check the username, token validity, repository selection, and repository access.\n'
            fi
            continue
        fi

        : > "$git_error"
        log "Checking GitHub Contents write permission with a push dry-run (no commit or upload)..."
        if GIT_TERMINAL_PROMPT=0 git -C "$PROJECT_DIR" \
            push --dry-run "$SELECTED_HTTPS_URL" main >/dev/null 2>"$git_error"; then
            rm -f -- "$git_error"
            ok "GitHub token passed read access and push dry-run. Encrypted credential helper configured."
            return 0
        fi

        if git_push_failed_only_due_to_divergence "$git_error"; then
            report_remote_divergence "HTTPS/PAT"
            print_git_diagnostic "$git_error"
            rm -f -- "$git_error"
            return 0
        fi
        warn "GitHub read access succeeded, but the push dry-run failed. Git diagnostic:"
        print_git_diagnostic "$git_error"
        rm -f -- "$git_error"
        if (( attempt < 3 )); then
            printf 'Check Contents: Read and write permission, repository selection, and branch protection rules.\n'
        fi
    done

    return 1
}

ensure_github_host_key() {
    local known_hosts="$HOME/.ssh/known_hosts" scan_file fingerprint answer
    mkdir -p "$HOME/.ssh"
    chmod 700 "$HOME/.ssh"
    if ssh-keygen -F github.com -f "$known_hosts" >/dev/null 2>&1; then
        log "A GitHub host key is already present in known_hosts; SSH will verify it normally."
        return 0
    fi

    printf '\nGitHub SSH host-key verification\n'
    printf 'No github.com host key is present in %s.\n' "$known_hosts"
    printf 'The installer will retrieve the public host key, but will NOT trust it automatically.\n'
    printf 'Compare the fingerprint below with GitHub’s official documentation in your browser:\n'
    printf 'https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints\n\n'
    scan_file="$(mktemp "$HOME/.ssh/.github-hostkey.XXXXXX")"
    if ! ssh-keyscan -T 10 -t ed25519 github.com > "$scan_file" 2>/dev/null || [[ ! -s "$scan_file" ]]; then
        rm -f -- "$scan_file"
        warn "Could not retrieve GitHub's SSH host key."
        return 1
    fi
    fingerprint="$(ssh-keygen -lf "$scan_file" -E sha256 2>/dev/null | head -n 1)"
    printf 'Retrieved fingerprint: %s\n' "$fingerprint"
    printf 'Have you independently verified that this exact fingerprint matches GitHub’s official page? [y/N]: '
    IFS= read -r answer
    if [[ "${answer,,}" != "y" && "${answer,,}" != "yes" ]]; then
        rm -f -- "$scan_file"
        warn "Host key was not trusted; SSH setup cancelled."
        return 1
    fi
    touch "$known_hosts"
    chmod 600 "$known_hosts"
    cat "$scan_file" >> "$known_hosts"
    rm -f -- "$scan_file"
    ok "Verified GitHub host key added to known_hosts."
}

configure_ssh_auth() {
    local key="$HOME/.ssh/missu_ed25519" public_key ssh_command public_key_tmp

    printf '\n%sSSH key authentication%s\n' "$BLUE" "$RESET"
    printf 'A dedicated Ed25519 key allows unattended shutdown synchronization.\n'
    printf 'For unattended use it has no passphrase; protect this device and the private key carefully.\n'
    printf 'An existing Missu key will be reused and never overwritten.\n\n'

    mkdir -p "$HOME/.ssh"
    chmod 700 "$HOME/.ssh"
    [[ ! -L "$key" && ! -L "$key.pub" ]] || {
        warn "The dedicated Missu SSH key path is a symbolic link; refusing to use it."
        return 1
    }
    if [[ -e "$key" && ! -f "$key" ]] || [[ -e "$key.pub" && ! -f "$key.pub" ]]; then
        warn "The dedicated SSH key path is not a regular file."
        return 1
    fi
    if [[ -f "$key" && ! -f "$key.pub" ]]; then
        public_key_tmp="$(mktemp "$HOME/.ssh/.missu-pub.XXXXXX")"
        if ! ssh-keygen -y -f "$key" > "$public_key_tmp"; then
            rm -f -- "$public_key_tmp"
            warn "Could not derive the public key from the existing private key."
            return 1
        fi
        mv -- "$public_key_tmp" "$key.pub"
    elif [[ ! -f "$key" && -f "$key.pub" ]]; then
        warn "A public key exists without its private key; refusing to overwrite or regenerate it."
        return 1
    elif [[ ! -f "$key" ]]; then
        ssh-keygen -q -t ed25519 -N "" -C "missu@$(hostname)" -f "$key" || return 1
    fi
    chmod 600 "$key"
    chmod 644 "$key.pub"
    public_key="$key.pub"

    if ! ensure_github_host_key; then
        return 1
    fi

    printf '\nAdd this public key in GitHub → Settings → SSH and GPG keys → New SSH key:\n\n'
    cat "$public_key"
    printf '\nAfter saving the key on GitHub, press Enter to test access...'
    IFS= read -r _

    printf -v ssh_command 'ssh -i %q -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes' "$key"
    local git_error
    git_error="$(mktemp "${TMPDIR:-/tmp}/missu-ssh-check.XXXXXX")"
    log "Checking SSH read access..."
    if ! GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="$ssh_command" \
        git -C "$PROJECT_DIR" ls-remote "$SELECTED_SSH_URL" HEAD >/dev/null 2>"$git_error"; then
        warn "GitHub SSH authentication/read access failed. Git diagnostic:"
        print_git_diagnostic "$git_error"
        rm -f -- "$git_error"
        return 1
    fi
    : > "$git_error"
    log "Checking SSH push permission with a dry-run (no commit or upload)..."
    if ! GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="$ssh_command" \
        git -C "$PROJECT_DIR" push --dry-run "$SELECTED_SSH_URL" main >/dev/null 2>"$git_error"; then
        if git_push_failed_only_due_to_divergence "$git_error"; then
            report_remote_divergence "SSH"
            print_git_diagnostic "$git_error"
            rm -f -- "$git_error"
            SELECTED_SSH_COMMAND="$ssh_command"
            return 0
        fi
        warn "SSH read access succeeded, but the push dry-run failed. Git diagnostic:"
        print_git_diagnostic "$git_error"
        rm -f -- "$git_error"
        return 1
    fi
    rm -f -- "$git_error"

    SELECTED_SSH_COMMAND="$ssh_command"
    ok "GitHub SSH authentication and push dry-run passed."
    return 0
}

configure_git_auth() {
    local mode confirm auth_ok remote_url old_origin old_upstream

    while true; do
        printf '\n%sGitHub synchronization setup%s\n' "$BLUE" "$RESET"
        printf 'Choose how this installation should authenticate to GitHub:\n'
        printf '  [1] HTTPS — use credentials already configured on this system\n'
        printf '  [2] HTTPS — create and securely store a Fine-grained PAT\n'
        printf '  [3] SSH — use a dedicated key for unattended synchronization\n'
        printf '  [4] Skip Git synchronization (local-only operation)\n'
        while true; do
            printf 'Choose 1/2/3/4: '
            if ! IFS= read -r mode; then
                die "Input stream closed while waiting for the Git synchronization choice. No selection was applied."
            fi

            if [[ "$mode" =~ ^[1-4]$ ]]; then
                break
            elif [[ -z "$mode" ]]; then
                warn "No selection entered. Please type 1, 2, 3, or 4."
            else
                warn "Unrecognized input. Please enter 1, 2, 3, or 4."
            fi
        done

        if [[ "$mode" == "4" ]]; then
            write_env_setting GIT_SYNC_ENABLED false
            warn "Git synchronization disabled. Local PrivateStore remains fully functional."
            return 0
        fi

        GIT_SYNC_USER_DISABLED="false"
        if ! set_fork_remote; then
            if [[ "$GIT_SYNC_USER_DISABLED" == "true" ]]; then
                return 0
            fi
            printf 'Try selecting a repository again? [Y/n]: '
            IFS= read -r confirm
            [[ "${confirm,,}" == "n" || "${confirm,,}" == "no" ]] && {
                write_env_setting GIT_SYNC_ENABLED false
                return 0
            }
            continue
        fi

        if [[ "$(git -C "$PROJECT_DIR" branch --show-current)" != "main" ]]; then
            warn "Missu synchronization requires the local main branch."
            continue
        fi

        auth_ok=0
        REMOTE_DIVERGED="false"
        case "$mode" in
            1)
                remote_url="$SELECTED_HTTPS_URL"
                local git_error
                git_error="$(mktemp "${TMPDIR:-/tmp}/missu-https-check.XXXXXX")"
                log "Testing existing HTTPS credentials against $remote_url (read access)..."
                if GIT_TERMINAL_PROMPT=0 git -C "$PROJECT_DIR" \
                    ls-remote "$remote_url" HEAD >/dev/null 2>"$git_error"; then
                    : > "$git_error"
                    log "Read access passed; checking push permission with a dry-run..."
                    if GIT_TERMINAL_PROMPT=0 git -C "$PROJECT_DIR" \
                        push --dry-run "$remote_url" main >/dev/null 2>"$git_error"; then
                        ok "Existing HTTPS credentials have read access and passed push dry-run."
                        auth_ok=1
                    elif git_push_failed_only_due_to_divergence "$git_error"; then
                        report_remote_divergence "HTTPS"
                        print_git_diagnostic "$git_error"
                        auth_ok=1
                    else
                        warn "HTTPS read access succeeded, but push dry-run failed. Git diagnostic:"
                        print_git_diagnostic "$git_error"
                    fi
                else
                    warn "Existing HTTPS read-access check failed. Git diagnostic:"
                    print_git_diagnostic "$git_error"
                fi
                rm -f -- "$git_error"
                ;;
            2)
                remote_url="$SELECTED_HTTPS_URL"
                configure_pat_credential_helper && auth_ok=1
                ;;
            3)
                remote_url="$SELECTED_SSH_URL"
                configure_ssh_auth && auth_ok=1
                ;;
        esac

        if (( auth_ok == 0 )); then
            printf '\nChoose another authentication method? [Y/n]: '
            IFS= read -r confirm
            if [[ "${confirm,,}" == "n" || "${confirm,,}" == "no" ]]; then
                write_env_setting GIT_SYNC_ENABLED false
                warn "Git synchronization disabled. Local-only operation remains available."
                return 0
            fi
            continue
        fi

        printf '\nCurrent changes that automatic shutdown sync may commit and upload:\n'
        git -C "$PROJECT_DIR" status --short
        printf '\nThe encrypted vault (private_store/vault.age) is included by design.\n'
        printf 'New non-ignored project files will also be included. Review .gitignore and the sync deny-list.\n'
        printf 'Enable automatic Git synchronization for this installation? [y/N]: '
        IFS= read -r confirm
        case "${confirm,,}" in
            y|yes) ;;
            *)
                write_env_setting GIT_SYNC_ENABLED false
                warn "Authentication is configured, but synchronization remains disabled. Origin was not changed."
                return 0
                ;;
        esac

        prompt_git_identity

        # Preserve the canonical project remote or previous origin before
        # replacing it, but do not mutate origin until all checks and opt-in pass.
        old_origin="$(git -C "$PROJECT_DIR" remote get-url origin 2>/dev/null || true)"
        old_upstream="$(git -C "$PROJECT_DIR" remote get-url upstream 2>/dev/null || true)"
        if [[ -n "$old_origin" && "$old_origin" != "$remote_url" ]]; then
            if [[ -z "$old_upstream" && ( "$old_origin" == "https://github.com/Contary925/Missu" || "$old_origin" == "https://github.com/Contary925/Missu.git" || "$old_origin" == "git@github.com:Contary925/Missu.git" || "$old_origin" == "ssh://git@github.com/Contary925/Missu.git" ) ]]; then
                git -C "$PROJECT_DIR" remote add upstream "$old_origin"
                log "Preserved the original canonical repository as upstream."
            elif [[ -z "$(git -C "$PROJECT_DIR" remote get-url previous-origin 2>/dev/null || true)" ]]; then
                git -C "$PROJECT_DIR" remote add previous-origin "$old_origin"
                log "Preserved the previous origin as previous-origin."
            fi
        fi
        if git -C "$PROJECT_DIR" remote get-url origin >/dev/null 2>&1; then
            git -C "$PROJECT_DIR" remote set-url origin "$remote_url"
        else
            git -C "$PROJECT_DIR" remote add origin "$remote_url"
        fi
        # A pre-existing remote.origin.pushurl takes precedence over origin's
        # fetch URL for pushes. Replace every configured push URL so shutdown
        # sync cannot silently target an old upstream or previous repository.
        git -C "$PROJECT_DIR" config --local --replace-all remote.origin.pushurl "$remote_url"

        if [[ "$mode" == "3" ]]; then
            git -C "$PROJECT_DIR" config --local core.sshCommand "$SELECTED_SSH_COMMAND"
        fi

        write_env_setting GIT_SYNC_ENABLED true
        ok "GitHub authentication verified; origin configured and Git synchronization enabled."
        if [[ "$REMOTE_DIVERGED" == "true" ]]; then
            warn "Remote main is ahead/diverged. Shutdown synchronization may fail until local and remote histories are reconciled."
            printf 'After setup, inspect the divergence with:\n'
            printf '  git fetch origin\n'
            printf '  git log --oneline --graph --decorate --left-right main...origin/main\n'
            printf 'Do not force-push unless you have deliberately reviewed and chosen that history rewrite.\n'
        fi
        log "The installer performed only a push dry-run; it did not create a commit or upload project data."
        return 0
    done
}

configure_git_sync() {
    local current_sync choice current_origin
    PROJECT_DIR="$TARGET_DIR"
    ENV_FILE="$PROJECT_DIR/.env"

    apply_git_sync_runtime_support
    current_sync="$(read_env_value GIT_SYNC_ENABLED)"

    if [[ "${current_sync,,}" == "true" ]]; then
        current_origin="$(git -C "$PROJECT_DIR" remote get-url origin 2>/dev/null || true)"
        printf '\n%sGit synchronization is already configured%s\n' "$GREEN" "$RESET"
        printf 'Current writable remote: %s\n' "${current_origin:-<not configured>}"
        printf '  [1] Keep the current configuration\n'
        printf '  [2] Reconfigure GitHub authentication and remote\n'
        printf '  [3] Disable Git synchronization\n'
        while true; do
            printf 'Choose 1/2/3: '
            IFS= read -r choice
            [[ "$choice" =~ ^[1-3]$ ]] && break
            warn "Choose 1, 2, or 3."
        done
        case "$choice" in
            1)
                ok "Existing Git synchronization configuration preserved."
                return 0
                ;;
            3)
                write_env_setting GIT_SYNC_ENABLED false
                warn "Git synchronization disabled. Local saves and normal shutdown remain enabled."
                return 0
                ;;
            2) ;;
        esac
    fi

    write_env_setting GIT_SYNC_ENABLED false
    printf '\n%sGit synchronization setup%s\n' "$BLUE" "$RESET"
    printf 'Missu can synchronize its encrypted vault and project changes with a writable GitHub repository.\n'
    printf 'Shutdown sync stages all non-ignored additions, modifications, and deletions (git add --all).\n'
    printf 'Sensitive local paths are checked again by private_store/sync.py before a commit is created.\n'
    printf 'Use the current origin if it is writable, or provide your own fork URL.\n'
    printf 'The installer will never perform a real push.\n'

    configure_git_auth

    if [[ "$(read_env_value GIT_SYNC_ENABLED)" == "true" ]]; then
        log "Git sync enabled. Startup uses safe fast-forward; shutdown commits and pushes changes."
    else
        log "Git sync disabled. The bot will save its encrypted vault locally and shut down normally."
    fi
}


show_summary() {
    printf '\n'
    printf '%sMissu installer — stages 1–5 complete%s\n' "$GREEN" "$RESET"
    printf 'Platform: %s\n' "$PLATFORM"
    printf 'Git:      %s\n' "$(git --version)"
    printf 'uv:       %s\n' "$(uv --version)"
    printf 'FFmpeg:   %s\n' "$(ffmpeg -version | head -n 1)"
    printf 'age:      %s\n' "$("$AGE_BIN" --version 2>&1 | head -n 1)"
    printf 'Python:   %s\n' "$(uv python find 3.13)"
    printf 'Project:  %s\n' "$TARGET_DIR"
    printf 'Git sync: %s\n' "$(read_env_value GIT_SYNC_ENABLED | tr '[:lower:]' '[:upper:]')"
    printf '\n'
    ok "PrivateStore: identity, recipients, and encrypted vault initialized and validated."

    if [[ -f "$HOME/.bashrc" ]]; then
        printf '\n'
        log "PATH configuration was saved to your shell startup files."
        log "To use uv in this already-open Bash terminal, run: source ~/.bashrc"
        log "Alternatively, open a new terminal."
    fi
}

main() {
    printf 'Missu installer %s\n\n' "$SCRIPT_VERSION"

    detect_platform
    ok "Detected platform: $PLATFORM"

    check_privileges

    case "$PLATFORM" in
        ubuntu|wsl2) install_ubuntu_packages ;;
        termux)      install_termux_packages ;;
    esac

    configure_local_bin_path
    ensure_age
    install_uv
    check_python
    clone_repository
    install_project_dependencies
    configure_application
    ensure_database_key
    initialize_private_store
    configure_git_sync
    show_summary
}

main "$@"
