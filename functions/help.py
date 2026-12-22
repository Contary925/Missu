
import functions.call_function



async def help(client, message, content):
    new_content = "help_" + content.strip().lower()
    called = await functions.call_function.call_function(
        client, message, new_content
    )

    if not called:
        text = """# Hello! I'm **Missu**, Kissu's personal Discord bot, written with discord.py.
Use **uwu** (or **уву**) as the command prefix.

**AI Assistant:** persistent AI conversations, multiple dialogues, automatic context management and research mode.
→ `uwu help ai`

**Music:** `play`, `pause`, `resume`, `skip`, `stop`, `queue`, `push`, `playnum`, `shuffle`, `repeat`, `link`, `np`, `pin`, `unpin`.
→ `uwu help music`

**Playlists & favlist:** save, organize, share and play your music collections.
→ `uwu help playlists` | `uwu help favlist`

**Lyrics:** search for song lyrics using Genius.
→ `uwu help lyrics`

**Interactions:** `hug`, `kiss`, `pat`, `bite`, `boop`, `spank`, `lick`, `bonk`.
→ `uwu help interactions`

**Personal aliases:** create shortcuts for user mentions.
→ `uwu help alias`

**GIFs:** view and manage interaction GIFs.
→ `uwu help gifs`

**Reactions & replies:** configure automatic reactions and replies to messages.
→ `uwu help react` | `uwu help reply`

**Miscellaneous:** `ping`, `choose`, `gamba`, `gamble`, `f`.
→ `uwu help misc`

**Administration:** `perms`, `reboot`, `gitpush`, `shutdown`.
→ `uwu help admin`

**Command aliases:** create shortcuts for complete commands.
→ `uwu help commandalias`

**Path of Steel:** play Missu's integrated text RPG.
→ `uwu help pos`

Use **uwu help [category]** to learn more about a command category.
Use **uwu help** to return to this page."""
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
    text = """# Play music from YouTube!

You must be in a voice channel to use music commands. If music is already playing, new songs are added to the queue.

## Playback

- `uwu play [source]` — play songs from a YouTube search, video link or playlist link.
- `uwu play [source] -s` — shuffle the search or playlist results.
- `uwu play [prompt] -select [count]` — choose from search results instead of automatically playing the first match. Defaults to 5 results; maximum 10.
- `uwu play np` — add the currently playing song to the queue.
- `uwu play favlist` — play your saved favourites.
- `uwu play all` / `uwu play everything` — play all songs saved in your favlist and playlists.
- `uwu play all -[playlist name]` — exclude a playlist from the combined collection.
- `uwu pause` / `uwu resume` — pause or resume playback.
- `uwu skip` (or `uwu next`) — skip the current song.
- `uwu stop` — stop playback, disconnect and clear the queue.
- `uwu repeat [count]` — repeat the current song. Defaults to once.

## Queue management

- `uwu queue` — view the queue. Long queues support pagination.
- `uwu queue remove [index]` — remove a queued song.
- `uwu queue remove last` — remove the last queued song.
- `uwu push [index]` — move a queued song to the next position.
- `uwu push last` — move the last queued song to the next position.
- `uwu push [source]` — add new songs to the front of the queue.
- `uwu playnum [index]` — immediately play a queued song.
- `uwu playnum last` — immediately play the last queued song.
- `uwu shuffle` — shuffle the queue.

## Pinned songs

Pinned songs have priority over regular queued songs.

- `uwu pin [index]` — pin a queued song and move it to the front of the queue.
- `uwu pin last` — pin the last queued song.
- `uwu pin [source]` — add new songs as pinned songs at the front of the queue.
- `uwu unpin [index]` — remove the pin from a queued song.
- `uwu unpin last` — unpin the last queued song.

Pinned songs remain ahead of ordinary songs when new tracks are added or the queue is shuffled. The currently playing song cannot be pinned or unpinned.

## Other commands

- `uwu link` (or `uwu ссылка`) — get a link to the currently playing song.
- `uwu np` — show the currently playing song and its YouTube link.

## Personal music collections

- `uwu favlist` — manage your favourite songs.
- `uwu playlist` — create, manage, share and play playlists.

See `uwu help favlist` and `uwu help playlists` for details."""
    await message.channel.send(text)



async def help_favlist(message):
    text = """# Save songs to your favourite music list!
1. `uwu favlist` — view your favlist.
2. `uwu favlist add [source]` — add a song using a YouTube search prompt or video link. Playlist links are not supported.
3. `uwu favlist add np` — add the currently playing song.
4. `uwu favlist remove [index]` — remove a song by its index.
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
    text = """# Create and manage playlists!

Your playlists are personal collections of YouTube songs.

## Managing your playlists

- `uwu playlist create [name]` — create a playlist.
- `uwu playlist delete [name]` — delete a playlist.
- `uwu playlist add [name] [source]` — add songs from a YouTube search, video link or playlist link.
- `uwu playlist add [name] np` — add the currently playing song.
- `uwu playlist remove [name] [index]` — remove a song by its index.
- `uwu playlist show [name]` — view a playlist. Long playlists support pagination.
- `uwu playlist showall` — list all your playlists.

Aliases:
- `+` = `add`
- `-` = `remove`

## Playing playlists

- `uwu playlist play [name]` — add a playlist to the music queue.
- `uwu playlist play [name] -s` — shuffle its songs.
- `uwu playlist push [name]` — add a playlist to the front of the queue.
- `uwu playlist pin [name]` — add a playlist as pinned songs, giving it priority over regular queued songs.
- `uwu playlist play many [name 1], [name 2]` — play multiple playlists in sequence.
- `uwu playlist play many [name 1], [name 2] -s` — shuffle the combined songs.

## Other users' playlists

You can browse and copy another user's playlists if they have enabled visibility.

- `uwu playlist browse [@user]` — list their playlists.
- `uwu playlist browse [@user] = [playlist name]` — view a specific playlist.
- `uwu playlist copy [@user] = [playlist name]` — copy a playlist.
- `uwu playlist copy [@user] = [playlist name] AS [new name]` — copy it under a different name.

Personal aliases can be used instead of user mentions.

Copying creates an independent collection. Changes to your copy do not affect the original playlist.

## Visibility

- `uwu playlist visibility on` — allow other users to browse and copy your playlists and view your favlist.
- `uwu playlist visibility off` — disable access to your collections.

Visibility is disabled by default.

## Default playlist

- `uwu playlistdefault set [name]` — set your default playlist.
- `uwu pld set [name]` — alias for the command above.
- `uwu playlistdefault [command]` — use your default playlist without specifying its name.

For example:
- `uwu playlistdefault add [source]`
- `uwu playlistdefault show`
- `uwu playlistdefault play`

Your default playlist must already exist.

**Note:** If music is already playing, playlist songs are added to the queue rather than interrupting the current track."""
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

Missu provides two AI modes with separate purposes.

## 1. Normal AI

`uwu ai [prompt]` (or `uwu ии [prompt]`)

Use this mode for:
- Everyday questions and explanations.
- Programming and technical assistance.
- Calculations and brainstorming.
- General conversation.

## 2. Deep AI — Research Mode

`uwu deepseek [prompt]` (or `uwu дипсик [prompt]`)

Use this mode when you need:
- Web research and source verification.
- Current or version-dependent information.
- Research into niche topics, games and obscure mechanics.
- Official documentation, item statistics and technical details.
- Answers supported by external sources.

Deep AI has access to web search and is instructed to verify information rather than rely solely on its internal knowledge.

Research may take longer than a normal AI response. Search availability, source quality and the amount of information found may vary.

## 3. Managing conversations

Normal AI conversations are saved separately for each user.

**Available commands:**

- `uwu ai ask [prompt]` — send a message to the current dialogue.
- `uwu ai clear` — clear the current dialogue.
- `uwu ai view` — view the current dialogue.
- `uwu ai browse` — list your saved dialogues.
- `uwu ai switch [name]` — select or create a dialogue with the specified name.

You can use `uwu ai [prompt]` directly without the `ask` subcommand.

### Conversation history

- Dialogues are stored persistently.
- The selected dialogue is remembered.
- Long histories are automatically compressed when they approach the context limit.
- Older messages are summarized while recent messages are preserved.
- The summary is stored in the dialogue history and can be inspected using `uwu ai view`.
- History viewing supports pagination. It opens at the newest page and provides buttons to navigate through older and newer messages.

The displayed history size is an estimate, not an exact tokenizer count.

### Important notes

- Normal AI and Deep AI are different modes. Use `uwu deepseek` when external research is needed.
- AI-generated answers can still contain mistakes. Verify critical information.
- Deep AI searches when required, but search results may be incomplete or unavailable.
- Previous conversation summaries preserve context, but should not be treated as independent evidence.

AI responses may take some time. Very long responses are automatically split into multiple Discord messages."""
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
  Users can react with 🇫 to pay their respects."""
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

**Start the game:**

`uwu pos`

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

`uwu pos add`

Opens the entity and game-content creation interface. This command is restricted to the bot owner.

Path of Steel is an integrated RPG module of Missu. Your character save is stored separately from ordinary AI conversations and music collections."""
    await message.channel.send(text)
