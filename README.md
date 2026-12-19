# Missu

A feature-rich Discord bot written in Python for personal and community use. Missu combines music playback, user-customizable interactions, playlists, AI-powered conversations, encrypted persistent user data, and an integrated text-based RPG.

**Repository:** https://github.com/Contary925/Missu

## Features

### Music
- Play music from supported URLs and search queries using `yt-dlp`.
- Manage playback queues independently for each Discord server.
- Pause, resume, skip, shuffle, repeat, and control playback.
- Search for multiple tracks and select a result interactively.
- Maintain personal favourites and playlists.
- Share playlists with other users through configurable visibility settings.
- Retrieve track links and lyrics.

### User interactions and customization
- GIF-based interactions, including hugs, kisses, pats, bites, and other actions.
- Custom reactions and automatic replies.
- Personal aliases and full command aliases.
- User-specific permissions and settings.

### AI integration
- AI conversations through OpenRouter.
- Multiple model configurations.
- A separate deep AI mode with web search capabilities.

### Private storage
- Persistent user data, playlists, preferences, AI history, memories, and notes.
- Encrypted storage using [age](https://github.com/FiloSottile/age).
- Hybrid post-quantum encryption using ML-KEM-768 and X25519 identities.
- Periodic autosaving and verified writes.
- Support for multiple devices with separate private identities.

### Path of Steel
- An integrated text-based RPG.
- Turn-based combat, character progression, enemies, skills, quests, equipment, crafting, and merchants.
- Data-driven game mechanics.
- Interactive Discord interfaces for creating and editing game entities, items, skills, drops, quests, and NPC data.

### Runtime management
- Automatic Git synchronization on startup and shutdown.
- Explicit synchronization through the `gitpush` command.
- Graceful shutdown with a final private-store save.
- Voice connection watchdog with automatic recovery attempts.
- Administrator-controlled reboot functionality.

---

## Requirements

- **Python 3.13 or newer**
- **Git**
- **FFmpeg**
- **uv** — Python project and dependency manager
- **age 1.3.1 or compatible version**
- A Discord bot application and token
- An OpenRouter API key

The bot is primarily developed for Linux environments. WSL2 and Termux can also be used, provided all dependencies are available.

## Installation

### 1. Fork and clone the repository

Missu performs automatic synchronization with the `origin` remote. Its Git synchronization code expects the `main` branch and requires permission to push changes.

For an independent installation, fork the repository first and use your own fork as the remote.

```bash
git clone https://github.com/<your-account>/Missu.git
cd Missu
```

Make sure that:

- The current branch is named `main`.
- `origin` points to your writable repository.
- Git authentication is configured.
- Git has a valid commit author name and email.

For example:

```bash
git remote -v
git branch --show-current

git config user.name "Your Name"
git config user.email "your-email@example.com"
```

### 2. Install system dependencies

**Ubuntu / WSL2**

```bash
sudo apt update
sudo apt install -y git ffmpeg
```

Install Python 3.13 and `uv` if they are not already available.

**Termux**

```bash
pkg update
pkg install git ffmpeg python golang
```

Install `uv` separately if needed.

### 3. Install Python dependencies

The repository includes `pyproject.toml` and `uv.lock`.

Install the project dependencies from the repository root:

```bash
uv sync
```

This creates the project virtual environment and installs the declared dependencies.

### 4. Configure the Discord application

Create a Discord application and bot through the [Discord Developer Portal](https://discord.com/developers/applications).

Enable the **Message Content Intent** under the bot's privileged gateway intents.

The bot needs appropriate server permissions, including:

- View channels and read messages.
- Send messages and embed links.
- Connect to voice channels.
- Speak in voice channels.
- Read message history.

### 5. Configure local files

Some configuration files are intentionally excluded from Git and must be created locally.

#### `.env`

Create `.env` in the project root:

```env
DISCORD_TOKEN=your_discord_bot_token
OPENROUTER_API_KEY=your_openrouter_api_key
AGE_IDENTITY_PATH=/absolute/path/to/age/identity-pq.txt
```

- `DISCORD_TOKEN` — Discord bot token.
- `OPENROUTER_API_KEY` — API key used by the AI integration.
- `AGE_IDENTITY_PATH` — absolute path to the age private identity used to decrypt the private vault.

Do not commit `.env` or share its contents.

#### `shared/ID.py`

This file is intentionally excluded from the repository because it contains local bot-owner configuration.

Create `shared/ID.py`:

```python
OWNER_ID = 123456789012345678
```

Replace the example value with your Discord user ID.

The `OWNER_ID` constant is used by the bot's owner-checking functionality. The file must exist before starting the bot because it is imported during startup.

---

## Private storage setup

Missu stores persistent user data in an encrypted vault managed by the `private_store` package.

The relevant files are:

```text
private_store/
├── __init__.py
├── manager.py
├── autosave.py
├── crypto.py
├── runtime.py
├── sync.py
├── recipients.txt
└── vault.age
```

### How it works

- `manager.py` — implements the `PrivateStore` interface and manages the vault's data.
- `crypto.py` — provides encryption, decryption, and atomic file writes through the age executable.
- `autosave.py` — periodically saves modified data without blocking the Discord event loop.
- `runtime.py` — initializes the store, manages its lifecycle, and integrates it with the Discord client.
- `sync.py` — handles Git synchronization during startup and shutdown.
- `recipients.txt` — contains public age recipient keys.
- `vault.age` — encrypted persistent data.

The vault contains the following top-level categories:

- `ai_history`
- `user_memory`
- `user_notes`
- `discord_users`

The vault uses schema version `1`. The application validates the expected categories and refuses to silently initialize a missing vault.

### Important: the repository's vault is not a universal default vault

The `vault.age` included in the repository is encrypted for the identities listed in its recipient configuration. A new installation does not automatically have the private keys required to decrypt it.

For an independent installation, create your own identity and initialize a separate vault. Do not expect to access another installation's private data.

### 1. Install age

Install age using your system package manager or the official instructions:

https://github.com/FiloSottile/age

On Termux, if the packaged executable has compatibility issues, it can be built using Go:

```bash
CGO_ENABLED=0 go install filippo.io/age/cmd/...@v1.3.1
```

Make sure `$HOME/go/bin` is included in `PATH`.

Verify the installation:

```bash
age --version
age-keygen --version
```

### 2. Generate a private identity

Generate a post-quantum hybrid identity:

```bash
mkdir -p ~/.config/missu/age

age-keygen -pq \
  -o ~/.config/missu/age/identity-pq.txt

chmod 600 ~/.config/missu/age/identity-pq.txt
```

The `-pq` option generates an ML-KEM-768 + X25519 hybrid identity.

Keep this private identity outside the repository. Never commit or share it.

### 3. Obtain the public recipient

Generate the corresponding public recipient:

```bash
age-keygen -y ~/.config/missu/age/identity-pq.txt
```

Add the resulting public key to `private_store/recipients.txt`.

Each recipient must occupy a separate line.

For a new independent installation, replace the existing recipient list with the public keys belonging to your own devices. Do not remove recipients from an existing shared installation unless you intend to revoke their access.

### 4. Initialize a new vault

If you are creating a completely independent installation, first preserve the repository's existing encrypted vault outside the project directory:

```bash
mv private_store/vault.age "$HOME/missu-upstream-vault.age"
```

Make sure `private_store/recipients.txt` contains your own public recipient key or keys before continuing.

The following one-time initialization creates a new vault with empty categories and encrypts it for the configured recipients:

```bash
python3 - <<'PY'
from pathlib import Path

from private_store.manager import PrivateStore

identity = Path(
    "~/.config/missu/age/identity-pq.txt"
).expanduser().resolve()

store = PrivateStore(
    vault_path=Path("private_store/vault.age"),
    recipients_path=Path("private_store/recipients.txt"),
    identity_path=identity,
)

store.acquire_process_lock()

try:
    store.initialize(allow_create=True)
    store.save()
    print("Private vault initialized successfully.")
finally:
    store.close()
PY
```

The current identity must correspond to one of the public recipients in `recipients.txt`. The store verifies that the newly encrypted vault can be decrypted with that identity before saving it.

Do not run this initialization procedure against an existing vault that contains data you want to preserve.

### 5. Configure the identity path

Set `AGE_IDENTITY_PATH` in `.env`:

```env
AGE_IDENTITY_PATH=/home/user/.config/missu/age/identity-pq.txt
```

Use an absolute path appropriate for the device running the bot.

### Multiple devices

To run the same installation on multiple devices:

1. Generate a separate private identity on each device.
2. Obtain the public recipient for every identity.
3. Add all public recipients to `private_store/recipients.txt`.
4. Re-encrypt the existing vault for the updated recipient list.
5. Distribute the updated encrypted vault to the devices.
6. Configure each device to use its own private identity.

Each device only needs its own private identity.

If a device is lost or compromised, remove its recipient and re-encrypt the vault. Removing a recipient does not invalidate previously encrypted copies of the vault.

**Back up private identities securely.** Losing every identity capable of decrypting a vault means losing access to its contents.

---

## Running the bot

After completing the installation and configuration:

```bash
uv run main.py
```

The startup sequence performs the following operations:

1. Load local configuration and create the Discord client.
2. Acquire the private vault process lock.
3. Synchronize with the configured Git remote.
4. Initialize and validate the encrypted private store.
5. Attach the private store lifecycle to the Discord client.
6. Start the bot and initialize its background services.

If startup synchronization fails, the application refuses to proceed.

---

## Data storage

Missu uses several storage locations:

| Location | Purpose | Storage format |
|---|---|---|
| `private_store/vault.age` | User data, playlists, memories, AI history and notes | Encrypted |
| `private_store/recipients.txt` | Public encryption recipients | Plain text |
| `shared/*.json` | Shared configuration, reactions and responses | JSON |
| `PoS/saves/saves.json` | Path of Steel player saves | JSON |
| `PoS/src/**/*.json` | RPG entities, items, quests, skills and game configuration | JSON |

The private vault is encrypted, but not every data file in the repository is.

In particular, `PoS/saves/saves.json` contains RPG save data in plaintext. Keep your remote repository private if these saves contain information you do not want publicly accessible.

---

## Automatic Git synchronization

Missu includes a dedicated synchronization mechanism in `private_store/sync.py`.

### Startup

At startup, Missu:

- Checks that the current branch is `main`.
- Fetches updates from `origin`.
- Checks whether local and remote histories are compatible.
- Fast-forwards when the remote branch is ahead and the local working tree is clean.
- Refuses to merge divergent histories or overwrite local changes.

### Shutdown

During a normal shutdown, Missu:

1. Stops periodic autosaving.
2. Performs a final private-store save.
3. Fetches the latest remote state.
4. Checks for unresolved conflicts and incompatible history.
5. Stages working-tree changes.
6. Creates a commit if there are staged changes.
7. Pushes to `origin/main`.
8. Verifies that local and remote commits match.
9. Closes the Discord client and releases the private vault lock.

If synchronization fails, the application preserves the local vault and does not complete the normal shutdown sequence.

### Manual synchronization

The `gitpush` command can be used to save the private store and synchronize changes while the bot is running. It is restricted to the bot owner.

**Important:** the shutdown synchronization stages all non-ignored changes using `git add .`. Check `.gitignore` and your working tree carefully. Never leave private keys, `.env`, or unencrypted private data in files that Git can stage.

---

## Project structure

The following reflects the repository's actual organization. Some directories contain additional modules and data files.

```text
Missu/
├── main.py
├── login.py
├── auto_git_pull.py
├── auto_git_push.py
├── pyproject.toml
├── uv.lock
├── .python-version
├── .gitignore
│
├── classes/
│   ├── gif.py
│   ├── queue.py
│   └── user.py
│
├── functions/
│   ├── ai_mode.py
│   ├── alias.py
│   ├── call_function.py
│   ├── check_confirmation.py
│   ├── check_owner.py
│   ├── full_command_alias.py
│   ├── gamba.py
│   ├── gifs.py
│   ├── help.py
│   ├── help_ru.py
│   ├── interactions.py
│   ├── on_msg.py
│   ├── perms.py
│   ├── ping.py
│   ├── react.py
│   ├── reboot.py
│   ├── reply.py
│   ├── shutdown.py
│   └── music/
│       ├── music.py
│       ├── playlists.py
│       ├── find_lyrics.py
│       ├── get_link.py
│       ├── get_stream_url.py
│       ├── get_youtube_info.py
│       ├── select_youtube_song.py
│       └── watchdog.py
│
├── private_store/
│   ├── __init__.py
│   ├── manager.py
│   ├── autosave.py
│   ├── crypto.py
│   ├── runtime.py
│   ├── sync.py
│   ├── recipients.txt
│   └── vault.age
│
├── shared/
│   ├── intents.py
│   ├── gifs.json
│   ├── reactions.json
│   ├── responses.json
│   └── ID.py                 # Local file; not tracked by Git
│
└── PoS/
    ├── README.md
    ├── pos.py
    ├── test.py
    ├── saves/
    │   └── saves.json
    └── src/
        ├── NPC/
        ├── add/
        ├── items/
        ├── quests/
        ├── recipes/
        ├── skills/
        ├── stats/
        └── game modules
```

---

## Security notes

- Never commit Discord tokens, API keys, or private age identities.
- Keep `.env`, `shared/ID.py`, `cookies.txt`, and private identity files out of Git.
- Restrict access to private identity files (`chmod 600` on Linux).
- Maintain secure backups of private identities.
- Keep `recipients.txt` synchronized with the recipients used to encrypt the vault.
- Do not share decrypted vault contents.
- Remember that RPG save files and shared JSON configuration files are not encrypted.
- Use a private Git repository for deployments containing personal data.
- Do not remove or replace an existing vault without making a backup.

## License

See the repository for license information.