async def help(client, message, content):
    text = """# Hello! I'm **Missu**, Kissu's personal Discord bot.
Use **uwu** (or **уву**) as the command prefix.

**Music:** YouTube playback, queues and controls. → `uwu help music`
**Collections:** favlist, playlists and recommendations. → `uwu help favlist`, `uwu help playlists`, `uwu help recommendations`
**Music profile:** analyse your saved music. → `uwu help profile`
**AI:** chat, research and Missu-specific help. → `uwu help ai`
**Tutorials:** guided walkthroughs for music, collections, AI and Path of Steel. → `uwu tutorial [section]`
**Custom emojis:** personal/server aliases. → `uwu help emoji`
**Interactions & GIFs:** hug, kiss, pat, bite, boop and more. → `uwu help interactions`
**Automation:** aliases, reactions and replies. → `uwu help alias`, `uwu help commandalias`, `uwu help react`, `uwu help reply`
**Other:** choose, gamba, ping and Press F. → `uwu help misc`
**Administration:** permissions, reboot and Git sync. → `uwu help admin`
**Path of Steel:** interactive text RPG. → `uwu help pos`

Use `uwu help [category]` for details."""
    await message.channel.send(text)



async def help_alias(message):
    text = """# Personal aliases
Create shortcuts for mentions and use them in interaction commands.

1. `uwu alias add [name]=[mention]` — create an alias.
   Example: `uwu alias add Missu=<@1529029241566662746>`.
2. `uwu alias remove [name]` — remove an alias.
3. `uwu alias list` — show your aliases.

After creating an alias, you can use it instead of mentioning the user:
`uwu hug Missu`.

You must mention the user when creating an alias."""
    await message.channel.send(text)


async def help_interactions(message):
    text = """# Interact with other users!
Available interactions: `hug`, `kiss`, `pat`, `bite`, `boop`, `spank`, `lick`, `bonk`.

Examples:
- `uwu hug @User`
- `uwu kiss @User`
- `uwu pat @User`
- `uwu bite @User`
- `uwu bonk @User`
- `uwu spank @User`

Most interactions require mentioning another user. You can use a personal alias instead; see `uwu help alias`.

`uwu boop` and `uwu lick` do not require a target."""
    await message.channel.send(text)


async def help_gifs(message):
    text = """# Manage interaction GIFs
You can view GIFs for supported interactions:
`uwu gif list [type]`

Examples:
- `uwu gif list hug`
- `uwu gif list pat`
- `uwu gif list kiss`
- `uwu gif list bite`

Administrators can manage GIFs:
- `uwu gif add [type] [url]` — add a GIF.
- `uwu gif remove [type] [index]` — remove a GIF by its index.

Supported GIF types include `hug`, `pat`, `kiss`, `bite`, `lick` and `bonk`."""
    await message.channel.send(text)


async def help_react(message):
    text = """# Automatic reactions
1. `uwu react add [text] = [emoji]` — add a personal reaction.
   Example: `uwu react add hello = 👋`.
2. `uwu react remove [text]` — remove one of your reactions.
3. `uwu react list` — show your personal reactions.

**Global reactions (administrators only):**
4. `uwu react add [text] = [emoji] all` — add a reaction for everyone.
5. `uwu react remove [text] all` — remove a global reaction.
6. `uwu react listall` — show all global reactions.

You can also use `uwu reaction` instead of `uwu react`."""
    await message.channel.send(text)


async def help_reply(message):
    text = """# Automatic replies
1. `uwu reply add [text] = [response]` — add a personal automatic reply.
   Example: `uwu reply add good morning = Good morning!`.
2. `uwu reply remove [text]` — remove one of your replies.
3. `uwu reply list` — show your personal replies.

**Global replies (administrators only):**
4. `uwu reply add [text] = [response] all` — add a reply for everyone.
5. `uwu reply remove [text] all` — remove a global reply.
6. `uwu reply listall` — show all global replies.

Missu sends the configured response when a message contains the specified text."""
    await message.channel.send(text)



async def help_music(message):
    text = """# YouTube Music

Join a voice channel before using music commands. New songs are queued if playback is active.

**Playback**
- `play [source]` — play a YouTube search, video or playlist.
- `play [source] -s` — shuffle results.
- `play [prompt] -select [1–10]` — choose from search results (default 5).
- `play np` — queue the current song.
- `play favlist` — play your favourite songs.
- `play all [-playlist1 -playlist two]` — play saved songs, optionally excluding multiple playlists or `favlist`.
- Exclusion syntax: put a space before each hyphen and no space after it, e.g. `uwu play all -playlist1 -playlist two`. `favlist` can also be excluded.
- `play random [-t 0–100]` — play up to 20 songs selected from your collection. Default temperature: 25.
- `play recommendations [playlist1], [playlist2] [-t 0–100]` — get personalized recommendations using selected collections as seeds; omit the list to use the full collection.
- Temperature `0` selects the highest-rated songs deterministically. Higher values make selection more random and reduce the influence of ratings.
- Examples: `uwu play random -t 50`, `uwu play recommendations -t 50`.
- For random playback, `-t` can be combined with `-s` in either order.
- `pause`, `resume`, `skip` (`next`), `stop`, `restart`.
- `repeat [count]` — repeat the current song (default: 1).

**Queue**
- `queue` — view the queue.
- `queue remove [index|last|np|source]` — remove a queued song by position, the currently playing song's identity (`np`), a YouTube URL or a search query. The currently playing queue entry itself cannot be removed.
- `push [index|last|source]` — move a song or add new songs to the front.
- `playnum [index|last]` — immediately play a queued song.
- `shuffle` — shuffle the queue.

**Pinned songs**
- `pin [index|last|source]` — pin queued songs or add new pinned songs.
- `unpin [index|last]` — remove a pin.
Pinned songs have priority over regular songs. The current song cannot be pinned.

**Ratings**
- `like` / `dislike` — rate the current song.
- `skip` also affects its rating.

**Server settings (administrators)**
- `silent` — toggle silent mode for music Slash Commands only. Their responses become ephemeral while enabled; the interactive player remains visible to everyone. Prefix-command responses are unaffected.
- `volume [0.0–2.0]` — set playback volume.

**Player**
- `np` / `now playing` or `/music now-playing` — open the shared interactive player.
- The player shows the track thumbnail, playback state, progress, elapsed/total time, requester and queue count.
- Buttons: seek −10s/−30s/+10s/+30s, restart, pause/resume, skip, open queue, like/dislike and add to favlist.
- Player controls are available to members in the same voice channel as Missu.

**Other**
- `link` — get the current song's link.
- `favlist` / `playlist` — manage your collections.

See `uwu help favlist`, `uwu help playlists` and `uwu help recommendations` for details."""
    await message.channel.send(text)



async def help_favlist(message):
    text = """# Save songs to your favourite music list!
1. `uwu favlist` — view your favlist.
2. `uwu favlist add [source]` — add a song using a YouTube search prompt or video link. Playlist links are not supported.
3. `uwu favlist add np` — add the currently playing song. Slash equivalent: `/music favlist` → action `Add song`, query `np`.
4. `uwu favlist remove [index|np|source]` — remove one saved song by its index, the currently playing song (`np`), a YouTube video URL or a search query. A search query uses the first YouTube result. A YouTube video can be saved only once in your favlist, even if its URLs differ.
5. `uwu favlist clear` — clear your favlist.
6. `uwu play favlist` (or `uwu playfav`) — add all saved songs to the queue.
   Add `-s` to shuffle them: `uwu play favlist -s`.

**Explore other users' music:**
7. `uwu favlist browse [@user]` — view another user's favlist.
   Personal aliases can be used instead of mentions.

**Visibility settings:**
8. `uwu playlist visibility on` — allow other users to view your playlists and favlist.
9. `uwu playlist visibility off` — hide your playlists and favlist from other users.

Visibility is disabled by default. You can only browse another user's music if they have enabled visibility.

If music is already playing, saved songs will be added to the queue."""
    await message.channel.send(text)



async def help_playlists(message):
    text = """# Playlists

Your playlists are personal collections of YouTube songs.

**Manage**
- `playlist create [name]` / `delete [name]` / `rename [old name] as [new name]` — rename a playlist without changing its songs.
- `playlist add [name] [source|np]` — add songs or the current track. A YouTube video can appear only once in a playlist, even if its saved URLs differ.
- `playlist remove [name] [index|np|source]` — remove one song by its index, the currently playing song (`np`), a YouTube video URL or a search query. A search query uses the first YouTube result.
- `playlist show [name]` / `showall` — view a playlist or list all playlists.
- `playlist merge [name1], [name2] as [new name] [--delete-sources]` — merge two playlists into a new one; duplicate YouTube videos are kept only once. Source playlists are preserved by default; add `--delete-sources` to delete both after a successful merge. With deletion enabled, you can reuse either source playlist name for the merged result. `/playlist merge` has the equivalent `delete_sources` option (off by default).
- Playlist names cannot contain ` as ` (case-insensitive), which is reserved as the copy/merge separator.
- Aliases: `+` = add, `-` = remove.

**Playback**
- `playlist play [name] [-s]` — queue a playlist, optionally shuffled.
- `playlist push [name]` — add songs to the front.
- `playlist pin [name]` — add songs as pinned tracks.
- `playlist play many [name1], [name2] [-s]` — play multiple playlists, optionally shuffled.
- Slash commands have dedicated subcommands: `/playlist play`, `/playlist play-many`, `/playlist push`, `/playlist pin`, `/playlist show`, and `/playlist show-all`.
- `/play` is for song searches/URLs and supported music sources; do not use an undocumented `playlist:name` query.

**Browse and copy**
- `playlist browse [@user]` — list another user's playlists.
- `playlist browse [@user] = [name]` — view a playlist.
- `playlist copy [@user] = [name] [as new name]` — copy a playlist; `as` is case-insensitive.
- Slash: `/playlist browse` and `/playlist copy`.

The owner must enable visibility. Personal aliases can replace user mentions. Copies are independent of their originals.

**Visibility and default**
- `playlist visibility on/off` — allow or deny access to your playlists and favlist. Off by default.
- `playlist default set [name]` — choose your default playlist; Slash: `/playlist set-default`.
- Other playlist Slash actions have dedicated subcommands under `/playlist`; playlist-name options offer autocomplete. Alias: `pld`.

"""
    await message.channel.send(text)



async def help_lyrics(message):
    text = """# Find song lyrics using Genius!
1. `uwu lyrics [song name]` — search for a song on Genius.
   Example: `uwu lyrics Never Too Late Three Days Grace`.
2. `uwu lyrics np` — search for lyrics of the currently playing song.

You can also use the Russian alias `uwu текст`.
Missu attempts to retrieve the lyrics automatically. If that fails, a link to the Genius page may still be available."""
    await message.channel.send(text)



async def help_ai(message):
    text = """# AI Assistant

Missu provides two AI modes.

**Normal AI**
- `uwu ai [prompt]` or `uwu ии [prompt]` — prefix commands.
- `/ai chat` — Slash command for chat and dialogue management.
- General questions, programming, calculations, explanations and brainstorming.

**Missu AI Help**
- `/ai help` with an optional `query` — ask how Missu commands and features work.
- The prefix equivalent is `uwu ai help [question]` (also `uwu ии помощь [вопрос]`).
- Leave the query empty for a short introduction to the assistant.

**Deep AI — Research Mode**
- `uwu deepseek [prompt]` or `uwu дипсик [prompt]`
- Web research, source verification, current information, niche topics and technical details.

Deep AI can use web search and is instructed to verify information. Search availability and source quality may vary; research can take longer.

**Dialogue management**

Normal AI conversations are saved separately for each user.

- `uwu ai [prompt]` — send a message directly.
- `uwu ai ask [prompt]` — same, explicit form.
- `uwu ai clear` — clear the current dialogue.
- `uwu ai view` — view its history.
- `uwu ai browse` — list saved dialogues.
- `uwu ai switch [name]` — select or create a dialogue.

**History**
- Dialogues persist between bot restarts.
- The selected dialogue is remembered.
- Long histories are automatically summarized: older messages are compressed while recent ones are preserved.
- Summaries are stored in the history and visible in `ai view`.
- History supports pagination and opens at the newest page.

Displayed history size is approximate. Use Deep AI for external research. AI answers and search results may contain errors or omissions; verify important claims."""
    await message.channel.send(text)



async def help_misc(message):
    text = """# Miscellaneous commands

**Ping**
- `uwu ping` — check Missu's response time.

**Random choice**
- `uwu choose [item 1], [item 2], ...` — choose a random item.
  Example: `uwu choose pizza, sushi, burger`.
- You can assign probabilities: `uwu choose pizza 70%, sushi 20%, burger`.
  The remaining probability is distributed equally among items without a specified percentage.
- Aliases: `uwu gamba` and `uwu gamble`.

**Saved choice lists**
- `uwu choose create [name] = [items]` — create a reusable list.
- `uwu choose add [name] [items]` — add items to a saved list.
- `uwu choose remove [name] [items]` — remove items from a saved list.
- `uwu choose show` — view your saved lists.
- `uwu choose [name]` — choose from a saved list.
  You can temporarily add or remove items: `uwu choose dinner + pasta - sushi`.

**Pay respects**
- `uwu f [name]` — start a 15-second "Press F to pay respects" event.
  Users can press the **Press F** button to pay their respects."""
    await message.channel.send(text)


async def help_admin(message):
    text = """# Administration commands

**Administrator:**
- `uwu reboot` — restart Missu.

**Bot owner:**
- `uwu perms set [user] [access_level]` — change a user's access level.
  Available levels: `default`, `admin` or `administrator`.
- `uwu gitpush` — upload local changes to GitHub.
- `uwu shutdown` — shut down Missu.

Use these commands with care!"""
    await message.channel.send(text)


async def help_commandalias(message):
    text = """# Custom command aliases

Create personal shortcuts for complete commands, including their arguments.

**Commands:**

- `uwu commandalias` — view your saved command aliases.
- `uwu commandalias view` — same as above.
- `uwu commandalias create [shortcut] = [command]` — create an alias.
- `uwu commandalias add [shortcut] = [command]` — same as `create`.
- `uwu commandalias delete [shortcut]` — delete an alias.
- `uwu commandalias remove [shortcut]` — same as `delete`.

**Example:**

`uwu commandalias add chill = uwu play favlist -s`

After creating it, simply send:

`uwu chill`

Missu will execute the saved command as if you had entered it directly.

**Important:**
- Aliases are personal to your Discord account.
- Shortcut names are case-insensitive.
- An existing shortcut cannot be created again.
- The words `commandalias` are prohibited in shortcut names and saved commands to prevent recursive interpretation.
- Removing an alias does not affect the command it previously represented."""
    await message.channel.send(text)



async def help_pos(message):
    text = """# Path of Steel — Text RPG

Play an interactive RPG directly in Discord.

**Start or continue the game:**

- Prefix: `uwu pos`
- Slash: `/pos` (action: **Start or continue game**)

Missu will check whether you already have a character save:
- If a save exists, you can continue playing with that character.
- Otherwise, you can start a new game.
- You can change your character's name when starting a new game.

Your character progress is saved persistently.

## Town

The main town provides access to the following activities:

1. **Hunt Monsters** — enter a dungeon and fight enemies.
2. **Inventory & Equipment** — manage your items and equipment.
3. **Blacksmith** — craft items.
4. **Church** — restore HP and MP.
5. **Merchant** — visit the merchant.
6. **Quests** — view and manage quests.
7. **Character Sheet** — inspect your character's stats.

The game uses interactive Discord buttons and menus.

**Game data management (bot owner only):**

- Prefix: `uwu pos add`
- Slash: `/pos` (action: **Add game data**)

Opens the entity and game-content creation interface. This action is restricted to the bot owner.

Path of Steel is an integrated RPG module of Missu. Your character save is stored separately from ordinary AI conversations and music collections."""
    await message.channel.send(text)

async def help_emoji(message):
    text = """# Custom emoji aliases

Save short names for Discord custom emojis. Missu automatically replaces them in your messages.

**Adding emojis**
- `uwu emoji add :name: ID` — add a static emoji by name and ID.
- `uwu emoji add a:name: ID` — add an animated emoji by name and ID.
- `uwu emoji add [sent emoji]` — add an actual custom emoji sent with the command.

Missu shows a preview before saving. Check that the emoji renders correctly, then press Confirm or Cancel.

**Personal aliases**
- `uwu emoji show` — show your aliases.
- `uwu emoji remove :name:` — remove a personal alias.

**Server-wide aliases**
- `uwu emoji add all [emoji]` — add an emoji for the whole server.
- `uwu emoji show all` — show server aliases.
- `uwu emoji remove all :name:` — remove a server alias.

Managing server aliases requires the Manage Messages permission.

**Usage**

Simply include a saved alias in an ordinary message:

`Hello :uwu: how are you?`

Missu replaces the alias and reposts the message through a webhook using your display name and avatar.

Personal aliases take priority over server aliases. Attachments and embeds are transferred, replies include a link to the original message, and long text is split into multiple parts.

The bot needs Manage Messages and Manage Webhooks permissions. Static and animated custom emojis are supported; regular Discord stickers are not."""
    await message.channel.send(text)

async def help_profile(message):
    text = """# Music Profile
Use `uwu profile` or `/profile` to view your saved music profile. Use `uwu profile refresh` or `/profile action: Refresh profile` to request a manual update. Profiles are cached in the SQLCipher database for 24 hours and are regenerated automatically when the cache expires. Manual refreshes are limited to once per hour; if an automatic update has just completed, Missu shows that latest profile instead of starting another generation. Listening statistics are recalculated every time the profile is viewed. If profile generation fails, the previously saved profile is kept and displayed.

Missu analyses up to 50 of your highest-rated saved tracks from your favlist and playlists. It combines YouTube metadata with your song ratings, then uses AI to describe your genres, moods and overall musical taste.

The profile also includes listening statistics collected while music is playing in Missu's voice channel:
- Total listening time.
- Number of playback sessions and unique tracks.
- Your most-listened tracks, with their listening time.

The listening tracker records session metadata and durations, not voice audio. A `YOUTUBE_API_KEY` is required for YouTube metadata retrieval; ordinary playback does not need this key."""
    await message.channel.send(text)


async def help_recommendations(message):
    text = """# Personalized music recommendations

Missu discovers music based on your saved songs, playlists and rating history.

**Get recommendations**
- `uwu play recommendations` — use your entire collection.
- `uwu play recommendations [playlist1], [playlist2]` — use selected playlists or `favlist` as seeds.

Up to 20 suitable tracks are added to the queue.

**How it works**
1. Songs from your collection are selected as seeds based on ratings and temperature.
2. YouTube Music Radio is queried in batches.
3. Duplicates, songs already in your collection and strongly disliked tracks are excluded.
4. If fewer than 20 results are found, you can keep them or complete the list using fallback recommendations. You can choose the genres.

Fallback recommendations are not offered when specific playlists are supplied.

**Tune your preferences**

Rate the currently playing song:
- `uwu like` — increase its rating by 20.
- `uwu dislike` — decrease by 100.
- `uwu skip` — decrease by 10 for a saved song or 30 for an unsaved song.

Other rating changes:
- Adding a song to the queue: +1.
- Starting playback: +10.
- Restarting a song: +5.

Ratings accumulate. Songs with a rating below -50 are excluded from recommendations.

Higher-rated songs are more likely to be selected as seeds. Use temperature to control this preference (integer 0–100, default 25): `0` deterministically prioritizes the highest-rated songs; higher values make seed selection more random. Example: `uwu play recommendations -t 50` or `/play recommendations temperature:50`. Results depend on YouTube Music availability."""
    await message.channel.send(text)