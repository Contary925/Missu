# Missu

A feature-rich Discord bot written in Python for personal and community use. Missu combines music playback, personalized recommendations, customizable emoji aliases, webhook-based message rendering, AI conversations, encrypted persistent user data, and an integrated text-based RPG — Path of Steel.

**Repository:** https://github.com/Contary925/Missu

## Navigation

[Music](#music) ·
[Recommendations](#personalized-recommendations) ·
[Emoji & Webhooks](#custom-emoji-aliases-and-webhook-rendering) ·
[AI](#ai-integration) ·
[Private Storage](#private-storage) ·
[Path of Steel](#path-of-steel) ·
[Installation](#installation) ·
[Git Sync](#git-synchronization) ·
[Project Structure](#project-structure) ·
[Security](#security-notes)

## Features

### Interactive tutorials

- `uwu tutorial [section]` or `/tutorial` opens a guided Discord UI walkthrough.
- Available sections: `general`, `music`, `playlists`, `favlist`, `recommendations`, `ai`, and `pos`.
- The General hub links to every tutorial. Every specialised tutorial can return to General.
- Optional exercises use Discord modals with input validation; users can skip them without completing the exercise.
- The Music tutorial links directly to the dedicated Playlists, Favlist, and Recommendations tutorials.

### Music

- `uwu now playing` or `/music now-playing` opens a shared player with track thumbnail, playback state, progress, elapsed/total time, requester and queue count. Members in the same voice channel can seek, pause/resume, restart, skip, rate the track, add it to their favlist, and browse the queue.

- Play music from supported URLs and search queries using `yt-dlp`.
- Manage playback queues independently for each Discord server.
- Pause, resume, skip, shuffle, repeat, and control playback.
- Search for multiple tracks and select a result interactively.
- Maintain personal favourites and playlists; share playlists with configurable visibility.
- Create, rename, delete, copy and merge playlists. Merging removes duplicate YouTube videos; source playlists are preserved by default, with an optional setting to delete them after a successful merge.
- Set a default playlist, browse other users’ public playlists, and copy them into your own collection.
- A YouTube video can be stored only once in each favlist or playlist, even when different URL forms identify the same video.
- Retrieve track links and lyrics.

**Removing songs**

Songs can be removed from a favlist or playlist by position, by using `np` for the currently playing track, or by supplying a YouTube video URL or search query:

```text
uwu favlist remove 3
uwu favlist remove np
uwu favlist remove https://youtu.be/VIDEO_ID
uwu playlist remove My Playlist np
uwu playlist remove My Playlist Never Too Late Three Days Grace
uwu queue remove https://www.youtube.com/watch?v=VIDEO_ID
```

For a search query, Missu uses the first YouTube search result. URL matching is based on the YouTube video ID rather than the exact URL, so watch, Shorts, live, embed and youtu.be links to the same video match. A removal deletes only the first matching entry; it does not remove every duplicate from legacy data. Queue removal supports a position, `last`, `np` or a URL/search query, but never removes the currently playing queue entry.
- Generate personalized recommendations using saved music and song feedback.
- Play a random selection of tracks from the user's saved music collection.

### Music profile

Use `uwu profile` or `/profile` to view a profile of your musical taste. Use `uwu profile refresh` or `/profile` with the **Refresh profile** action to request a manual update. Missu analyses up to 50 of your highest-rated saved tracks (favlist and playlists), combines YouTube Data API metadata with your song ratings, and uses AI to describe your genres, moods and overall preferences.

Generated profiles are stored in the SQLCipher database and reused for 24 hours. Manual refreshes are limited to once per hour; automatic refreshes do not consume this allowance. Listening statistics are recalculated on every profile view. If generation fails, Missu keeps and displays the previous cached profile instead of replacing it with an empty result.

The profile also includes listening statistics collected by the playback tracker:
- Total listening time.
- Number of playback sessions and unique tracks.
- Your most-listened tracks, with their listening time.

Profile metadata retrieval requires a YouTube Data API v3 key in `YOUTUBE_API_KEY`. This key is not used for ordinary music playback.

### Personalized recommendations

Use `uwu play recommendations` or `/play recommendations` to generate a queue of up to **20 recommended tracks**. Optionally select one or more playlists (including `favlist`) as recommendation seeds.

Missu uses the user's saved music collection as seed material, retrieves related tracks through YouTube Music radio recommendations (`ytmusicapi`), and selects suitable candidates using the user's song ratings.

The recommendation process:
1. Selects seed tracks using weighted random sampling based on user ratings.
2. Retrieves related tracks through YouTube Music Radio.
3. Removes duplicates, seed tracks, already saved tracks and strongly disliked tracks.
4. Selects up to 20 suitable recommendations for the queue.

**Selection temperature**

Temperature controls how strongly song ratings influence random selection and recommendation seed selection. It accepts an integer from **0 to 100** and defaults to **25**.

- `0` — deterministic selection by rating, prioritizing the highest-rated songs.
- Higher values make the selection more random and reduce the influence of ratings.
- The parameter changes which saved songs are selected (or used as recommendation seeds); it does not change the number of recommendations requested.

Prefix examples:
```text
uwu play random -t 50
uwu play recommendations -t 50
```

Slash Command examples:
```text
/play random temperature:50
/play recommendations temperature:50
```

For random playback, prefix commands accept `-t` and `-s` in either order. Slash commands use the `temperature` option.

If the initial seed selection does not produce enough results, Missu can use additional seeds as a fallback. When recommendations are requested from explicitly selected playlists, the fallback behavior is restricted.

Feedback influences future recommendations:

| Action | Rating change |
|---|---:|
| Add a track to the queue | +1 |
| Track starts playing | +10 |
| `like` | +20 |
| Manually skip a saved track | -10 |
| Manually skip a track not in the saved collection | -30 |
| `dislike` | -100 |

Automatic track completion does not apply a manual-skip penalty. Tracks with a rating below -50 are excluded from recommendation candidates.

### Random playback

Use `uwu play random` to add up to **20 randomly selected tracks** from your saved music collection to the queue.

Unlike ordinary uniform random selection, this command takes user ratings into account:
- Higher-rated tracks have a greater probability of being selected.
- Lower-rated tracks are less likely to appear.
- Each track can be selected only once in a single batch.

Use the `temperature` option to control the balance between rating-based selection and randomness (range **0–100**, default **25**). At `0`, the highest-rated tracks are selected deterministically; higher values make the selection increasingly random.

Prefix: `uwu play random -t 50`
Slash: `/play random temperature:50`

Random selection uses weighted sampling without replacement. It does not require YouTube Music radio recommendations.

### Custom emoji aliases and webhook rendering

Missu supports personal and server-wide aliases for custom Discord emoji.

- Add an emoji by sending the actual custom emoji, or by providing its name and ID.
- Personal aliases are available to their owner; server-wide aliases are available in the server.
- Personal aliases take precedence over server aliases when names conflict.
- Preview an alias before confirming it.
- List and remove aliases using the emoji commands.

Examples:

```text
uwu emoji add :uwu: 123456789012345678
uwu emoji add a:uwu: 123456789012345678
uwu emoji add <:uwu:123456789012345678>
uwu emoji show
uwu emoji remove :uwu:
uwu emoji add all <:uwu:123456789012345678>
uwu emoji show all
uwu emoji remove all :uwu:
```

When a message contains a recognized alias, Missu can render it through a Discord webhook using the original author's display name and avatar. The original message is removed after the webhook message is successfully sent. Attachments and embeds are carried over where supported; reply context is represented with a link to the original message and, where appropriate, a user mention. Long messages may be split into multiple webhook messages.

The bot needs the relevant channel permissions, including **Manage Messages** and **Manage Webhooks**, for this functionality. Users managing server-wide aliases also need the appropriate server permission.

### User interactions and customization

- GIF-based interactions, including hugs, kisses, pats, bites, and other actions.
- Custom reactions and automatic replies.
- Personal aliases and full command aliases.
- User-specific permissions and settings.

### Slash Commands

Missu also exposes frequently used features through Discord Slash Commands. Use Discord's `/` command picker; options and subcommands are shown by Discord.

- `/play search` — search for a song/video/URL. Its options are limited to search selection, shuffle, pushing and pinning.
- `/play random` — play up to 20 randomly selected saved songs; `temperature` controls rating influence.
- `/play recommendations` — generate recommendations, optionally using selected playlists and/or `favlist` as seeds. Playlist autocomplete reflects the user's own collections. Recommendations are already randomized, so there is no shuffle option.
- `/play everything` — play saved songs, optionally excluding selected playlists and `favlist`.
- **Silent mode** affects music Slash Commands only: their responses are ephemeral while it is enabled. The interactive music player remains visible to everyone. Prefix-command responses are not affected.
- `/playlist create`, `/playlist rename`, `/playlist delete` — create, rename or delete a playlist. Renaming preserves its songs and cannot overwrite an existing playlist.
- `/playlist add` and `/playlist remove` — manage tracks; removal accepts a position, `np`, YouTube URL or search query.
- `/playlist merge` — combine two playlists into a new one, keeping each YouTube video once. The optional `delete_sources` setting removes the originals after a successful merge; it is off by default. When enabled, the result may reuse the name of either source playlist.
- `/playlist play`, `/playlist play-many`, `/playlist push`, `/playlist pin` — play playlists or add their tracks to the queue.
- `/playlist show`, `/playlist show-all`, `/playlist set-default`, `/playlist visibility`, `/playlist browse` and `/playlist copy` — inspect and configure playlists or copy another user's public playlist.
- `/queue` — show the current queue; its `remove` option accepts a queue position, `last`, `np`, YouTube URL or search query. The currently playing queue entry cannot be removed.
- `/ai chat` — use Normal AI and manage dialogues.
- `/ai help` — ask the Missu AI Help assistant about bot commands and features.
- `/deepseek` — use Deep AI research mode.

Other common playback controls are available as top-level commands, including `/skip`, `/pause`, `/resume`, `/stop`, `/queue`, `/shuffle` and `/push`. Less frequently used music commands are grouped under `/music`.

### AI integration

Missu provides two AI modes powered by OpenRouter.

**Normal AI**

- General conversation, explanations, programming assistance, calculations and brainstorming.
- Supports image attachments for image analysis and visual questions.
- Uses a configurable chain of models with automatic fallback when a model is unavailable.
- Retries requests after temporary API failures and rate limits.

**Deep AI**

- A separate research-oriented mode with web-search capabilities.
- Intended for current information, technical research, source verification and questions requiring external references.
- Uses a dedicated model configuration and search tools.

**Dialogue management**

AI conversations are stored separately for each user.

Available commands:

| Command | Description |
|---|---|
| `uwu ai [question]` | Send a message to Normal AI (prefix command) |
| `/ai chat` | Open the Normal AI chat and dialogue-management actions |
| `/ai help` | Ask the Missu-specific AI Help assistant |
| `uwu deepseek [question]` or `/deepseek` | Send a request to Deep AI |
| `uwu ai clear` or `/ai chat` → Clear dialogue | Clear the selected dialogue |
| `uwu ai view` or `/ai chat` → View history | View dialogue history |
| `uwu ai browse` or `/ai chat` → Browse dialogues | List available dialogues |
| `uwu ai switch [name]` or `/ai chat` → Switch dialogue | Select or create a dialogue |

**Conversation history**

- Dialogues persist between bot restarts.
- Each user has an independently selected dialogue.
- Long histories are automatically compressed when their estimated size exceeds the configured limit.
- Compression attempts to summarize older messages while preserving recent context.
- The summarization process uses a primary model and a fallback model.
- If both summarization attempts fail, a local fallback retains recent messages and explicitly marks omitted historical context.
- History viewing supports pagination and opens on the newest page.

The configured history limits are approximately 12,000 tokens before compression and 7,000 tokens as the target size afterward. Token counts are estimates.

**Important**

- Image analysis is available in Normal AI; it is handled separately from text-only requests.
- Deep AI can use external web search, but search results may be incomplete or unavailable.
- AI-generated responses may contain errors. Verify important information independently.
- Automatic history compression can lose older details, especially when the local fallback is used.

Long AI responses are automatically split into multiple Discord messages.

### Persistent storage and listening analytics

Missu uses two separate encrypted storage systems:

**PrivateStore**
- User collections, preferences, AI history, memories, notes and Path of Steel saves.
- Encrypted with [age](https://github.com/FiloSottile/age), using hybrid ML-KEM-768 and X25519 identities.
- Periodic autosaving and verified writes.
- Supports multiple devices with separate private identities.

**SQLCipher listening database**
- Stored locally at `data/missu.db`.
- Encrypted with SQLCipher using the 256-bit hexadecimal `DATABASE_KEY` from `.env`.
- Tracks song metadata, playback sessions and listening intervals for non-bot members in Missu's voice channel while music is playing.
- Records Discord user IDs, voice-channel IDs, playback/requester associations and session timestamps/durations. It does not record voice audio.
- Used to calculate personal listening time, playback totals, unique tracks and most-listened tracks for Music Profile.

The installer generates `DATABASE_KEY` automatically. It is preserved on subsequent installer runs. Losing or changing this key makes the existing SQLCipher database unreadable; back it up securely alongside the database. Do not share it or commit it to Git.

### Path of Steel

- An integrated text-based RPG, available through `uwu pos` or `/pos`.
- Turn-based combat, character progression, enemies, skills, quests, equipment, crafting, and merchants.
- Data-driven game mechanics.
- Interactive Discord interfaces for creating and editing game entities, items, skills, drops, quests, and NPC data. The game-data editor is available through `uwu pos add` or `/pos` with the **Add game data** action (bot owner only).

### Runtime management

- Optional Git synchronization on startup and shutdown.
- Explicit synchronization through the `gitpush` command when Git sync is enabled.
- Graceful shutdown with a final private-store save.
- Voice connection watchdog with automatic recovery attempts.
- Administrator-controlled reboot functionality.

---

## Supported platforms

The interactive installer (`setup.sh`, currently version **0.8.0**) supports:

- Ubuntu
- Ubuntu on WSL2
- Termux on Android

It requires `age` **1.3.1 or newer** with working post-quantum identity support. The installer tests the exact `age` and `age-keygen` binaries it will use with an encryption/decryption round trip; an older system package is not accepted just because the command exists.

The installer provisions the system tools, Python 3.13 environment, project dependencies (including SQLCipher and `ytmusicapi`), application configuration, encrypted PrivateStore, and the SQLCipher database key. On Ubuntu and WSL2 it uses `sudo` when installing system packages. Run it as your regular user, **not as root**.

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
3. Install Python 3.13 and synchronize the locked project dependencies; verify that SQLCipher is importable and encryption support is active.
4. Clone Missu (or validate an existing checkout without overwriting it).
5. Configure the application and generate a cryptographically random 256-bit `DATABASE_KEY` when one is not already present.
6. Generate the private age identity and public recipient, then initialize and validate a new encrypted vault.
7. Configure optional GitHub synchronization.

You will be asked for:

| Value | Required | Purpose |
|---|---:|---|
| Discord bot token | Yes | Authenticates the bot with Discord |
| OpenRouter API key | Yes | Enables Missu's AI integration |
| Premium OpenRouter API key | No | Separate key for Deep AI; falls back to the regular OpenRouter key if omitted |
| Genius API token | No | Enables Genius-dependent lyrics lookup |
| YouTube Data API v3 key | Yes | Retrieves video metadata for Music Profile; not used for ordinary playback |
| SQLCipher database key | Generated automatically | 256-bit key stored in `.env`; do not change or regenerate it for an existing database |
| Age identity path | Yes | Location where the installer creates the private encryption identity |
| Discord owner ID | Yes | Identifies the owner for privileged commands |

The installer explains where to obtain each value. Secret inputs are masked. Keep your Discord token, OpenRouter key, and private age identity confidential.

For the Discord bot, create an application in the [Discord Developer Portal](https://discord.com/developers/applications) and enable **Message Content Intent** under the bot's privileged gateway intents.

Create an OpenRouter API key at [openrouter.ai/keys](https://openrouter.ai/keys). API usage may require an account balance or an available free model.

For Music Profile, enable **YouTube Data API v3** in a Google Cloud project and create an API key at [Google Cloud Credentials](https://console.cloud.google.com/apis/credentials). Restrict the key to YouTube Data API v3 where possible. Keep it private; Missu stores it in `.env`.

To find your Discord user ID, enable Developer Mode in Discord's Advanced settings, then right-click your profile and select **Copy User ID**.

### 4. Configure GitHub synchronization (optional)

The installer offers four choices:

1. **Use existing HTTPS credentials** — use credentials already configured for Git.
2. **HTTPS with a GitHub Personal Access Token (PAT)** — enter a token with access to the selected repository.
3. **SSH key** — the installer generates an SSH key and guides you through adding its public key to GitHub.
4. **Skip Git synchronization** — keep the installation local-only.

For PAT authentication, create a fine-grained token that grants **Contents: Read and write** access to the repository you select. The installer masks the token input and stores it encrypted using the installation's age recipient. It does not put the token in the repository URL or `.env`.

The installer downloads the project source from the official Missu repository. Git synchronization is configured separately: you must enter the HTTPS or SSH URL of **your own writable GitHub repository named `Missu`**. There is no default synchronization repository, and the existing `origin` is not selected automatically. Enter `-` to disable synchronization.

The installer validates repository access before changing `origin`. It supports existing HTTPS credentials, an encrypted fine-grained PAT, or a dedicated SSH key. For PAT mode, the token is encrypted with the installation's age recipient and stored under `.missu/`; the age binary path used by the credential helper is the exact binary validated by the installer.

Before enabling synchronization, the installer displays the working-tree changes that may be committed and uploaded. It tests push access using a dry run; it does **not** create a commit or perform a real push during installation. A non-fast-forward rejection is reported as remote-history divergence, not as an authentication failure. The installer will not pull, merge, rebase, overwrite, or force-push to resolve it.

Git synchronization is optional. If disabled, Missu still saves its encrypted vault locally and shuts down normally.

### 5. Start Missu

After the installer reports that all stages completed:

```bash
cd Missu
uv run main.py
```

Run the command from the Missu project directory. The installer creates the project directory beside `setup.sh`. It also saves the required PATH configuration in the shell startup files. If `uv` is not found in the Bash terminal that was already open during installation, run `source ~/.bashrc` or open a new terminal; the installer cannot modify the environment of its parent shell.

---

## Updating and reinstalling

The installer is safe to run again against an existing `Missu/` checkout: it validates the repository and does not automatically pull or overwrite project files. Existing application configuration is detected and can be kept or updated through the prompts.

Do not delete or replace `private_store/vault.age` or your private age identity when updating. They contain the encrypted persistent data and the key needed to access it.

To update the bot's source code, use the configured Git workflow or update the checkout deliberately after ensuring that your local changes and encrypted data are safe.

---

## Private storage and data safety

Missu stores persistent user data in an encrypted vault managed by the `private_store` package. This includes Path of Steel character saves and game progress.

Important files:

```text
.env                    # DATABASE_KEY and API credentials (0600)
data/missu.db           # SQLCipher-encrypted listening database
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

The vault is encrypted, but not every project data file is. Shared configuration JSON files and other application resources may be stored in plaintext. Review `.gitignore` and the repository visibility before enabling synchronization.

### Multiple devices

To use the same encrypted vault on multiple devices, each device needs its own private age identity. Add each device's public recipient to the vault's recipient configuration and re-encrypt the vault for the updated recipient set before distributing it. Keep each private identity on its respective device.

Removing a recipient from the current recipient list does not invalidate older copies of the vault encrypted for that recipient. Treat backups accordingly.

---

## Git synchronization

When enabled, Missu uses `private_store/sync.py`.

### Startup
- Checks that the current branch is `main`.
- Fetches updates from `origin`.
- Fast-forwards only when the remote branch is ahead and the local working tree is clean.
- Leaves the local branch alone when it is ahead of the remote.
- Refuses to overwrite local changes or automatically reconcile divergent histories.

### Shutdown
- Stops periodic autosaving and saves the private store.
- Fetches the latest remote state and checks branch compatibility.
- Stages additions, modifications, and deletions with `git add --all` (Git ignore rules still apply).
- Checks staged paths against an explicit deny-list before creating a commit.
- Creates a commit when there are staged changes, pushes to `origin/main` without force, and verifies that local and remote commits match.

If the remote branch has commits missing locally, shutdown synchronization refuses to push. It does not pull, merge, rebase, or force-push automatically. Resolve the history deliberately before retrying.

If synchronization is disabled (`GIT_SYNC_ENABLED=false`), the private vault is still saved locally and the Discord client can shut down normally.

The deny-list is a second safety layer, not a replacement for `.gitignore`. Keep `.env`, `.missu/`, SSH private keys, age identities, and unencrypted private data out of Git. Review `git status --short` and `.gitignore` before enabling automatic synchronization.

The owner-only `gitpush` command can request synchronization while the bot is running, provided Git synchronization is enabled.

---

## Data locations

| Location | Purpose | Format |
|---|---|---|
| `private_store/vault.age` | User data, playlists, memories, AI history, notes, and Path of Steel saves | Encrypted |
| `private_store/recipients.txt` | Public encryption recipients | Plain text |
| `data/missu.db` | Track metadata, playback sessions and listener intervals | SQLCipher-encrypted |
| `.env` | Local application settings and secrets, including `DATABASE_KEY` | Plain text, file permissions restricted by installer |
| `shared/*.json` | Shared configuration, reactions, and responses | JSON |
| `shared/ID.py` | Local bot-owner configuration | Python |

Path of Steel player saves are stored in PrivateStore, not in a separate plaintext `PoS/saves/` directory.

---

## Project structure

The following is a high-level overview of the project structure.

```text
Missu/
├── main.py
├── login.py
├── auto_git_pull.py
├── auto_git_push.py
├── pyproject.toml
├── uv.lock
│
├── classes/
│   ├── gif.py
│   ├── guild.py
│   ├── queue.py
│   └── user.py
│
├── functions/
│   ├── ai/
│   │   ├── ai_helper.py
│   │   ├── ai_mode.py
│   │   ├── backup_file_reader.py
│   │   ├── history_manage.py
│   │   └── prompts.py
│   ├── commands/
│   │   ├── context.py
│   │   ├── definitions.py
│   │   ├── registry.py
│   │   └── slash.py
│   ├── database/
│   │   ├── manager.py
│   │   ├── models.py
│   │   ├── repository.py
│   │   ├── runtime.py
│   │   └── schema.py
│   ├── emojis/
│   │   ├── emojis.py
│   │   └── webhooks.py
│   ├── music/
│   │   ├── find_lyrics.py
│   │   ├── get_link.py
│   │   ├── get_stream_url.py
│   │   ├── get_youtube_info.py
│   │   ├── music.py
│   │   ├── playback_lifecycle.py
│   │   ├── player.py
│   │   ├── playlists.py
│   │   ├── select_youtube_song.py
│   │   ├── server_voice_settings.py
│   │   ├── session_tracker.py
│   │   ├── watchdog.py
│   │   └── recommendations/
│   ├── profile/
│   │   ├── build_music_profile.py
│   │   ├── build_profile.py
│   │   ├── get_songs_metadata.py
│   │   └── music_analyzer.py
│   ├── tutorial.py
│   ├── call_function.py
│   ├── help.py
│   ├── help_ru.py
│   └── on_msg.py
│
├── private_store/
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
│   ├── ID.py
│   ├── reactions.json
│   └── responses.json
│
└── PoS/
    ├── README.md
    ├── pos.py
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

`functions/ai/` contains AI request handling, dialogue history management, prompts and backup functionality.

`functions/commands/` defines the shared command registry and builds Discord Slash Commands. Prefix and Slash commands are dispatched through the same command layer.

`functions/database/` manages the SQLCipher database, schema migrations, track metadata, playback sessions and listener statistics.

`functions/music/` contains playback, queues, playlists, player UI, voice connection recovery, session tracking and recommendation logic.

`functions/profile/` builds music profiles from saved collections, song ratings, YouTube metadata and SQLCipher listening statistics.

`functions/call_function.py` contains the central command dispatcher.

---

## Security notes

- Never commit Discord tokens, API keys, `DATABASE_KEY`, or private age identities.
- Keep `.env`, `data/missu.db`, `shared/ID.py`, SSH private keys, and age identity files out of Git.
- Back up `data/missu.db` and its matching `DATABASE_KEY` together. Never regenerate the key for an existing database.
- The installer restricts permissions on sensitive local configuration and identity files.
- Back up private age identities securely.
- Keep `recipients.txt` consistent with the recipients used to encrypt the vault.
- Do not share decrypted vault contents.
- Review the contents of every file Git may stage before enabling automatic synchronization.
- Use a private Git repository if the synchronized project contains personal or otherwise sensitive data.

## License

See the repository for license information.
