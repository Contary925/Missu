# Missu

A feature-rich Discord bot written in Python. Missu provides music playback, playlists, AI-powered interactions, user memory, and additional utilities.

## Features

- **Music playback** — play tracks from supported URLs and search queries.
- **Queue management** — manage, shuffle, and navigate the playback queue.
- **Playlists** — create, manage, and share user playlists with configurable visibility.
- **AI integration** — interact with language models through OpenRouter.
- **Private storage** — encrypted storage for sensitive user data.
- **User memory and notes** — persistent user-specific information.
- **Automatic synchronization** — synchronize the bot's source code with its Git repository during startup and shutdown.
- **Voice connection watchdog** — monitor and recover Discord voice connections.

## Requirements

- Python 3.13+
- Git
- FFmpeg
- Go (only if you need to build `age` yourself)
- [age](https://github.com/FiloSottile/age) 1.3.1 or compatible version
- A Discord bot application and token

The bot is primarily developed and tested on Linux environments. WSL2 and Termux can also be used, provided all required dependencies are available.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Contary925/Missu.git
cd Missu
```

The bot uses Git for automatic synchronization. Make sure the repository has a valid `origin` remote and that Git authentication is configured if the repository requires it.

### 2. Install system dependencies

On Ubuntu / WSL2:

```bash
sudo apt update
sudo apt install -y git ffmpeg
```

Install Python 3.13 and `uv` if they are not already available.

On Termux:

```bash
pkg update
pkg install git ffmpeg python golang
```

Install `uv` separately if needed.

### 3. Install Python dependencies

Create a virtual environment and install the project dependencies:

```bash
uv sync
```

Activate the environment if you prefer running Python directly:

```bash
source .venv/bin/activate
```

### 4. Configure environment variables

Create a `.env` file in the project root.

Example:

```env
DISCORD_TOKEN=your_discord_bot_token
OPENROUTER_API_KEY=your_openrouter_api_key

AGE_IDENTITY_PATH=/absolute/path/to/age/identity-pq.txt
```

Set `AGE_IDENTITY_PATH` to the private identity file belonging to the device running the bot.

Do not commit `.env` or private identity files to Git.

Additional environment variables may be required by optional integrations. Check the relevant modules for their configuration.

## Private storage setup

Missu uses [age](https://github.com/FiloSottile/age) to encrypt persistent private data.

The encrypted storage is located in:

```text
private_store/
├── recipients.txt
└── vault.age
```

- `recipients.txt` contains public recipient keys.
- `vault.age` contains encrypted data.
- Private identity files are stored outside the repository.

Each device should have its own identity. The corresponding public recipient must be included in `private_store/recipients.txt`.

### 1. Install age

Install age using your system package manager or the official installation instructions:

https://github.com/FiloSottile/age

On Termux, if the packaged executable has compatibility issues, it can be built using Go:

```bash
CGO_ENABLED=0 go install filippo.io/age/cmd/...@v1.3.1
```

Make sure `$HOME/go/bin` is included in `PATH`.

### 2. Generate an identity

Generate a post-quantum identity:

```bash
mkdir -p ~/.config/missu/age

age-keygen -pq \
  -o ~/.config/missu/age/identity-pq.txt

chmod 600 ~/.config/missu/age/identity-pq.txt
```

The `-pq` option generates a hybrid ML-KEM-768 + X25519 identity.

### 3. Obtain the public recipient

```bash
age-keygen -y ~/.config/missu/age/identity-pq.txt
```

Add the resulting public key to `private_store/recipients.txt` on the machine responsible for maintaining the encrypted vault.

Each recipient must occupy a separate line.

**Never share or commit private identity files.** Public recipient keys can be safely stored in the repository.

### 4. Initialize the encrypted vault

The encrypted vault must be initialized explicitly before the bot can use it.

If an existing vault is available, make sure the current device has a matching private identity and that the vault has been encrypted for its recipient.

For a new installation, create an initial vault using the project's supported initialization procedure. Do not replace an existing vault with an empty one.

The bot intentionally refuses to silently create a missing vault.

### 5. Configure the identity path

Set `AGE_IDENTITY_PATH` in `.env`:

```env
AGE_IDENTITY_PATH=/home/user/.config/missu/age/identity-pq.txt
```

Use an absolute path appropriate for the current environment.

### Multiple devices

To run Missu on multiple devices:

1. Generate a separate identity on each device.
2. Add every device's public recipient to `recipients.txt`.
3. Re-encrypt the existing vault for all recipients.
4. Distribute the updated encrypted vault to the devices.
5. Configure each device to use its own private identity.

A device does not need another device's private key.

If a device is compromised or lost, remove its recipient and re-encrypt the vault. Merely deleting the recipient from `recipients.txt` does not invalidate previously encrypted copies.

## Running the bot

After configuring the environment and initializing the private storage:

```bash
uv run main.py
```

Make sure the bot has the required Discord permissions and that its token is valid.

## Automatic Git synchronization

Missu includes automatic Git synchronization.

The repository must have a valid remote configuration and the running environment must be able to authenticate with GitHub.

Keep in mind that automatic synchronization operates on the repository working tree. Do not store private keys, `.env` files, or unencrypted private data inside tracked files.

## Project structure

```text
Missu/
├── main.py
├── music.py
├── playlists.py
├── private_store/
│   ├── manager.py
│   ├── autosave.py
│   ├── crypto.py
│   ├── recipients.txt
│   └── vault.age
├── shared/
├── commands/
├── .env
├── .gitignore
└── pyproject.toml
```

The exact structure may evolve as the project develops.

## Security notes

- Never commit Discord tokens, API keys, or private age identities.
- Keep private identity files outside the repository.
- Restrict access to private identity files (`chmod 600` on Linux).
- Keep secure backups of private identities.
- Do not share decrypted vault contents.
- Keep `recipients.txt` synchronized with the recipients used to encrypt the vault.

## License

See the repository for license information.