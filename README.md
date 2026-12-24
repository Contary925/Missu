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
- Optional Git synchronization on startup and shutdown.
- Explicit synchronization through the `gitpush` command when Git sync is enabled.
- Graceful shutdown with a final private-store save.
- Voice connection watchdog with automatic recovery attempts.
- Administrator-controlled reboot functionality.

---

## Supported platforms

The interactive installer supports:

- Ubuntu
- Ubuntu on WSL2
- Termux on Android

The installer provisions the system tools, Python 3.13 environment, project dependencies, application configuration, and encrypted PrivateStore. On Ubuntu and WSL2 it uses `sudo` when installing system packages. Run it as your regular user, **not as root**.

## Installation

### 1. Get the installer

Download `setup.sh` from the repository:

```bash
curl -fL \
  https://raw.githubusercontent.com/Contary925/Missu/main/setup.sh \
  -o setup.sh
```

Alternatively, download `setup.sh` from the repository page using a browser and place it in the directory where you want the Missu project directory to be created.

> The download command requires `curl` to be available before the installer starts. If it is not installed, download the file through a browser or install `curl` using your platform's package manager first.

### 2. Run the installer

From the directory containing `setup.sh`:

```bash
bash setup.sh
```

The installer creates a `Missu/` directory next to `setup.sh`. It does not require you to clone the repository or manually install Git, FFmpeg, Python dependencies, or `age`.

Do not run the installer with `sudo` or as root. It requests elevated privileges itself when needed.

### 3. Complete the interactive setup

Follow the prompts. The installer will:

1. Detect the platform and install required system packages.
2. Install or prepare `age` with post-quantum identity support and install `uv`.
3. Install Python 3.13 and synchronize the locked project dependencies.
4. Clone Missu (or validate an existing checkout without overwriting it).
5. Configure the application.
6. Generate the private age identity and public recipient, then initialize and validate a new encrypted vault.
7. Configure optional GitHub synchronization.

You will be asked for:

| Value | Required | Purpose |
|---|---:|---|
| Discord bot token | Yes | Authenticates the bot with Discord |
| OpenRouter API key | Yes | Enables Missu's AI integration |
| Genius API token | No | Enables Genius-dependent lyrics lookup |
| Age identity path | Yes | Location where the installer creates the private encryption identity |
| Discord owner ID | Yes | Identifies the owner for privileged commands |

The installer explains where to obtain each value. Secret inputs are masked. Keep your Discord token, OpenRouter key, and private age identity confidential.

For the Discord bot, create an application in the [Discord Developer Portal](https://discord.com/developers/applications) and enable **Message Content Intent** under the bot's privileged gateway intents.

Create an OpenRouter API key at [openrouter.ai/keys](https://openrouter.ai/keys). API usage may require an account balance or an available free model.

To find your Discord user ID, enable Developer Mode in Discord's Advanced settings, then right-click your profile and select **Copy User ID**.

### 4. Configure GitHub synchronization (optional)

The installer offers four choices:

1. **Use existing HTTPS credentials** — use credentials already configured for Git.
2. **HTTPS with a GitHub Personal Access Token (PAT)** — enter a token with access to the selected repository.
3. **SSH key** — the installer generates an SSH key and guides you through adding its public key to GitHub.
4. **Skip Git synchronization** — keep the installation local-only.

For PAT authentication, create a fine-grained token that grants **Contents: Read and write** access to the repository you select. The installer masks the token input and stores it encrypted using the installation's age recipient. It does not put the token in the repository URL or `.env`.

The installer starts with the official Missu repository as the project source. For synchronization, you can keep the current remote if you have write access, or enter a writable repository URL (for example, your own fork). The original project remote is preserved as `upstream` when a different writable remote is selected.

Before enabling synchronization, the installer displays the working-tree changes that may be committed and uploaded. It tests push access using a dry run; it does **not** perform a real commit or push during installation.

Git synchronization is optional. If disabled, Missu still saves its encrypted vault locally and shuts down normally.

### 5. Start Missu

After the installer reports that all stages completed:

```bash
cd Missu
uv run main.py
```

Run the command from the Missu project directory. The installer creates the project directory beside `setup.sh`.

---

## Updating and reinstalling

The installer is safe to run again against an existing `Missu/` checkout: it validates the repository and does not automatically pull or overwrite project files. Existing application configuration is detected and can be kept or updated through the prompts.

Do not delete or replace `private_store/vault.age` or your private age identity when updating. They contain the encrypted persistent data and the key needed to access it.

To update the bot's source code, use the configured Git workflow or update the checkout deliberately after ensuring that your local changes and encrypted data are safe.

---

## Private storage and data safety

Missu stores persistent user data in an encrypted vault managed by the `private_store` package.

Important files:

```text
private_store/
├── manager.py
├── autosave.py
├── crypto.py
├── runtime.py
├── sync.py
├── recipients.txt
└── vault.age
```

- `manager.py` manages the private data store.
- `crypto.py` provides encryption, decryption, and atomic file writes through `age`.
- `autosave.py` periodically saves modified data.
- `runtime.py` manages the store lifecycle and integrates it with the Discord client.
- `sync.py` handles Git synchronization.
- `recipients.txt` contains public age recipient keys.
- `vault.age` contains encrypted persistent data.

The installer creates a separate private identity and vault for the installation. It does not provide access to another installation's private data. Keep the private identity safe and back it up securely: losing every identity capable of decrypting a vault means losing access to its contents.

The vault is encrypted, but not every project data file is. In particular, Path of Steel save files and shared configuration JSON files may be stored in plaintext. Review `.gitignore` and the repository visibility before enabling synchronization.

### Multiple devices

To use the same encrypted vault on multiple devices, each device needs its own private age identity. Add each device's public recipient to the vault's recipient configuration and re-encrypt the vault for the updated recipient set before distributing it. Keep each private identity on its respective device.

Removing a recipient from the current recipient list does not invalidate older copies of the vault encrypted for that recipient. Treat backups accordingly.

---

## Git synchronization

When enabled, Missu uses `private_store/sync.py`.

### Startup
- Checks that the current branch is `main`.
- Fetches updates from `origin`.
- Fast-forwards when the remote branch is ahead and the local working tree is clean.
- Refuses to overwrite local changes or automatically reconcile divergent histories.

### Shutdown
- Stops periodic autosaving.
- Saves the private store.
- Fetches the latest remote state and checks for incompatible history.
- Stages non-ignored changes, creates a commit when needed, and pushes to `origin/main`.
- Verifies that local and remote commits match before completing shutdown.

If synchronization is disabled, the private vault is still saved locally and the Discord client can shut down normally.

The shutdown synchronization stages changes using `git add .`. Check `.gitignore` and your working tree carefully. Never leave private keys, `.env`, or unencrypted private data in files that Git can stage.

The owner-only `gitpush` command can request synchronization while the bot is running, provided Git synchronization is enabled.

---

## Data locations

| Location | Purpose | Format |
|---|---|---|
| `private_store/vault.age` | User data, playlists, memories, AI history, and notes | Encrypted |
| `private_store/recipients.txt` | Public encryption recipients | Plain text |
| `.env` | Local application settings and secrets | Plain text, file permissions restricted by installer |
| `shared/*.json` | Shared configuration, reactions, and responses | JSON |
| `shared/ID.py` | Local bot-owner configuration | Python |
| `PoS/saves/` | Path of Steel player saves | JSON |

Not all local data is encrypted. Keep sensitive plaintext data out of public repositories.

---

## Project structure

The following is a high-level overview; some directories contain additional modules and data files.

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
│   └── ID.py                 # Local owner configuration
│
└── PoS/
    ├── README.md
    ├── pos.py
    ├── test.py
    ├── saves/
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
- Keep `.env`, `shared/ID.py`, SSH private keys, and age identity files out of Git.
- The installer restricts permissions on sensitive local configuration and identity files.
- Back up private age identities securely.
- Keep `recipients.txt` consistent with the recipients used to encrypt the vault.
- Do not share decrypted vault contents.
- Review the contents of every file Git may stage before enabling automatic synchronization.
- Use a private Git repository if the synchronized project contains personal or otherwise sensitive data.

## License

See the repository for license information.
