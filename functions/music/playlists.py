from classes.user import User
from functions.music.get_youtube_info import get_youtube_info
from classes.queue import Queue
from classes.guild import Guild
from functions.music.music import add_and_play
import asyncio
import re
import discord
from functions.music.music import music_queues #warning: this is a global variable!
#it is, however, only being accessed and changed through guild_id keys.
#be careful when mutating it!

async def playlist(client, message, content, shuffle=False):
    HANDLERS = {
            "create": playlist_create,
            "set default": set_default_playlist,
            "add": add_to_playlist,
            "+": add_to_playlist,
            "remove": remove_from_playlist,
            "-": remove_from_playlist,
            "delete": playlist_delete,
            "rename": playlist_rename,
            "play": play_playlist,
            "play many": play_multiple_playlists,
            "push": play_playlist,
            "pin": play_playlist,
            "show": show_playlist,
            "showall": show_playlists,
            "visibility": set_playlists_visibility,
            "browse": view_users_playlists,
            "copy": copy_users_playlist,
            "merge": merge_playlists
        }
    COMMAND_KEYS = sorted(HANDLERS.keys(), key=len, reverse=True)
    content = content.strip()
    if content.casefold().endswith("-s"):
        shuffle = True
        content = content[:-2].strip()
    for cmd in COMMAND_KEYS:
        if content.casefold() == cmd or content.casefold().startswith(cmd + " "):
            args = content[len(cmd):].strip()
            handler = HANDLERS[cmd]
            pushing = True if cmd in ["push", "pin"] else False
            pinning = True if cmd == "pin" else False
            if cmd in {"play", "play many", "push", "pin"}:
                return await handler(
                    client, message, args, pushing, pinning, shuffle=shuffle
                )
            return await handler(client, message, args, pushing, pinning)
    await message.channel.send('Invalid syntax! Usage: uwu playlist [create/delete/add/remove/play] [arguments]. Example: uwu playlist create Three Days Grace')
            
def _make_playlist_action(action):
    async def command(client, message, content="", shuffle=False):
        return await playlist(
            client,
            message,
            f"{action} {content}".strip(),
            shuffle=shuffle,
        )
    return command


playlist_create_command = _make_playlist_action("create")
playlist_set_default_command = _make_playlist_action("set default")
playlist_add_command = _make_playlist_action("add")
playlist_remove_command = _make_playlist_action("remove")
playlist_delete_command = _make_playlist_action("delete")
playlist_rename_command = _make_playlist_action("rename")
playlist_play_command = _make_playlist_action("play")
playlist_play_many_command = _make_playlist_action("play many")
playlist_push_command = _make_playlist_action("push")
playlist_pin_command = _make_playlist_action("pin")
playlist_show_command = _make_playlist_action("show")
playlist_show_all_command = _make_playlist_action("showall")
playlist_visibility_command = _make_playlist_action("visibility")
playlist_browse_command = _make_playlist_action("browse")
playlist_copy_command = _make_playlist_action("copy")


async def set_default_playlist(client, message, args, pushing=False, pinning=False):
    user = User(message.author.id)
    playlist_name = args.strip()
    if not playlist_name:
        return await message.channel.send("❌ Please specify a playlist name.")
    if playlist_name not in user.playlists:
        return await message.channel.send(f'❌ Cannot find playlist "{playlist_name}"!')
    user.default_playlist = playlist_name
    user.data_update("default_playlist", playlist_name)
    await message.channel.send(
        f'Done setting your default playlist to **{playlist_name}**.'
    )


async def playlist_default(client, message, content, shuffle=False):
    user = User(message.author.id)
    if content.casefold().strip().endswith("-s"):
        shuffle = True
        content = content.strip()[:-2].strip()
    if content.strip().startswith('set'): 
        user.default_playlist = content.split('set')[1].strip()
        user.data_update('default_playlist', content.split('set')[1].strip())  
        await message.channel.send(f'Done setting your default playlist to **{content.split('set')[1].strip()}**.')
    else:
        if user.default_playlist is None:
            return await message.channel.send('Default playlist not set!')
        if not user.default_playlist in user.playlists:
            return await message.channel.send(f'Playlist **{user.default_playlist}** is set as default but does not exist!')
        [command, args] = (content+' ').split(' ', maxsplit=1) #an extra space prevents breaking if there's only one space
        command = command.strip()
        args = args.strip()
        content = command + ' ' + user.default_playlist + ' ' + args
        await playlist(client, message, content, shuffle=shuffle)

async def playlist_create(client, message, args, pushing=False, pinning=False):
    user = User(message.author.id)
    match user.playlist_create(args):
        case True:
            await message.channel.send(f'✅ Successfully created the playlist "{' '.join(args.replace(',', ' ').split())}"!')
        case False:
            await message.channel.send(f'❌ A playlist "{' '.join(args.replace(',', ' ').split())}" already exists!')

async def playlist_rename(client, message, args, pushing=False, pinning=False):
    match = re.fullmatch(r"\\s*(.+?)\\s+as\\s+(.+?)\\s*", args, re.IGNORECASE)
    if not match:
        return await message.channel.send(
            "❌ Invalid syntax! Usage: uwu playlist rename old_name as new_name."
        )

    old_name, new_name = match.group(1).strip(), match.group(2).strip()
    result = User(message.author.id).playlist_rename(old_name, new_name)
    if result == "renamed":
        return await message.channel.send(
            f'✅ Renamed playlist **{old_name}** to **{new_name}**.'
        )
    if result == "missing_source":
        return await message.channel.send(f'❌ No playlist "{old_name}" found.')
    if result == "already_exists":
        return await message.channel.send(f'❌ A playlist named "{new_name}" already exists.')
    if result == "same_name":
        return await message.channel.send("❌ The new name is the same as the current name.")
    return await message.channel.send(
        '❌ The new playlist name cannot contain " as " or the excluded-list delimiter " -".'
    )


async def playlist_delete(client, message, args, pushing=False, pinning=False):
    user = User(message.author.id)
    match user.playlist_delete(args):
        case True:
            await message.channel.send(f'✅ Successfully deleted the playlist "{args}"!')
        case False:
            await message.channel.send(f'❌ No playlist "{args}" found.')

async def add_to_playlist(client, message, args, pushing=False, pinning=False):
    user = User(message.author.id)
    song_name = None
    playlists = user.playlists
    for playlist in sorted(playlists, key=len, reverse=True):
        if args.startswith(playlist+" "):
            song_name = args.split(playlist, maxsplit=1)[1]
            break
    if song_name is None:
        return await message.channel.send('❌ Incorrect playlist name!')
    if song_name.strip() == 'np':
        guild_id = message.guild.id
        queue = music_queues.setdefault(guild_id, Queue())
        songs = [queue.current_song]
        if songs == [None]:
            return await message.channel.send('❌ Nothing is currently playing!')
    else:
        song_name = song_name.strip()
        await message.channel.send('Searching for your song...')
        songs = await get_youtube_info(song_name)
    added = []
    for song in songs:
        if user.add_to_playlist(playlist, song):
            added.append(song)
    count = len(added)
    if not count:
        return await message.channel.send("❌ No songs were added; they may already be in the playlist.")
    match count:
        case 0:
            return await message.channel.send("❌ Couldn't find your song...")
        case 1:
            title = added[0]["title"]
            return await message.channel.send(f'✅ Added the song **{title.replace('*', '\\*')}** to playlist **{playlist}**!')
        case _:
            return await message.channel.send(f'✅ Added {count} songs to playlist **{playlist}**!')

async def remove_from_playlist(client, message, args, pushing=False, pinning=False):
    user = User(message.author.id)
    index = None
    playlists = user.playlists
    for playlist in sorted(playlists, key=len, reverse=True):
        if args.startswith(playlist+" "):
            index = args.split(playlist, maxsplit=1)[1]
            break
    if index is None:
        return await message.channel.send('❌ Incorrect playlist name!')
    index = index.strip()
    if index.isdigit():
        song_title = user.remove_from_playlist(playlist, int(index))
    else:
        if index.casefold() == "np":
            queue = music_queues.get(message.guild.id)
            target_song = queue.current_song if queue else None
            if target_song is None:
                return await message.channel.send("❌ Nothing is currently playing!")
        else:
            songs = await get_youtube_info(index)
            if not songs:
                return await message.channel.send(f"❌ Couldn't find anything for **{index}**.")
            target_song = songs[0]
        song_title = user.remove_from_playlist(playlist, target_song)
    if song_title is None:
        return await message.channel.send("❌ The song was not found in that playlist!")
    return await message.channel.send(f'✅ Removed the song "{song_title.replace('*', '\\*')}" from the playlist "{playlist}"!')
    

async def play_playlist(client, message, args, pushing=False, pinning=False, shuffle=False):
    if args.endswith('-s'):
        shuffle = True
        args = args[:-2].strip()
    user = User(message.author.id)
    if not args in user.playlists:
        return await message.channel.send(f'❌ Cannot find playlist "{args}"!')
    playlist = user.playlists[args]
    if playlist == {}:
        return await message.channel.send(f'❌ The playlist is empty!')
    if message.author.voice is None:
        await message.channel.send(
            "❌ You must be in a voice channel to use this command!"
        )
        return
    songs = []
    for song_url in playlist:
        songs.append({
            "title": playlist[song_url],
            "webpage_url": song_url 
        })
    process_message = await message.channel.send('Processing songs in background...')
    await add_and_play(message, songs, process_message, shuffle, pushing, pinning)

async def play_multiple_playlists(client, message, args, pushing=False, pinning=False, shuffle=False):
    if args.endswith('-s'):
        shuffle = True
        args = args[:-2].strip()
    user = User(message.author.id)
    requested_playlists = [part.strip() for part in args.split(',') if part.strip()]
    playlists = []
    not_found = []
    for requested_playlist in requested_playlists:
        if requested_playlist in user.playlists:
            playlists.append(user.playlists[requested_playlist])
        elif requested_playlist == "favlist":
            playlists.append(user.favlist)
        else:
            not_found.append(requested_playlist)
    if len(playlists) == 0:
        return await message.channel.send("Couldn't find any matching playlists!")
    if len(not_found) != 0:
        text = "Couldn't find the following playlists: "
        for playlist_name in not_found:
            text += f"\n - {playlist_name}"
        await message.channel.send(text)
    if message.author.voice is None:
        await message.channel.send(
            "❌ You must be in a voice channel to use this command!"
        )
        return
    songs = []
    for playlist in playlists:
        for song_url in playlist:
            songs.append({
                "title": playlist[song_url],
                "webpage_url": song_url 
            })
    process_message = await message.channel.send('Processing songs in background...')
    await add_and_play(message, songs, process_message, shuffle, pushing, pinning)
    


class PlaylistPaginationView(discord.ui.View):
    def __init__(self, pages, owner_id):
        super().__init__(timeout=60)
        self.pages = pages
        self.owner_id = owner_id
        self.current_page = 0
        self.message = None

    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "Only the command author can control this pagination.",
                ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(label="⬅️", style=discord.ButtonStyle.secondary)
    async def previous_page(self, interaction, button):
        self.current_page = (self.current_page - 1) % len(self.pages)
        await interaction.response.edit_message(content=self.pages[self.current_page], view=self)

    @discord.ui.button(label="➡️", style=discord.ButtonStyle.secondary)
    async def next_page(self, interaction, button):
        self.current_page = (self.current_page + 1) % len(self.pages)
        await interaction.response.edit_message(content=self.pages[self.current_page], view=self)

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass


async def show_playlist(client, message, args, pushing=False, pinning=False):
    user = User(message.author.id, message.author.display_name)
    if args not in user.playlists:
        return await message.channel.send(
            f'❌ Cannot find playlist "{args}"!'
        )
    playlist = user.playlists[args]
    if not playlist:
        return await message.channel.send(
            f'❌ The playlist "{args}" is empty!'
        )
    songs = list(playlist.values())
    total_pages = (len(songs) + 19) // 20
    pages = []
    for page in range(total_pages):
        start = page * 20
        end = start + 20
        text = f"Showing {user.name}'s playlist **{args.strip()}**\n"
        for index, title in enumerate(songs[start:end], start=start + 1):
            text += f"{index}. {title}\n"
        pages.append(text)
    if total_pages == 1:
        return await message.channel.send(pages[0])
    pagination = PlaylistPaginationView(pages, message.author.id)
    sent_message = await message.channel.send(pages[0], view=pagination)
    pagination.message = sent_message

async def show_playlists(client, message, args, pushing=False, pinning=False):
    user = User(message.author.id)
    text = ''
    count = 0
    for playlist in user.playlists:
        count += 1
        text += f'{count}. **{playlist}**\n'
    if count == 0:
        return await message.channel.send("❌ You don't have any playlists!")
    return await message.channel.send(text)

async def set_playlists_visibility(clitne, message, args, pushing=False, pinning=False):
    user = User(message.author.id)
    match args.casefold():
        case "on":
            user.set_playlists_visibility(True)
            return await message.channel.send("Done! Now other users can view your playlists.")
        case "off":
            user.set_playlists_visibility(False)
            return await message.channel.send("Done! Now other users cannot view your playlists.")
        case _:
            return await message.channel.send("Invalid syntax! Usage: uwu playlist visibility on/off.")

async def view_users_playlists(client, message, args, pushing=False, pinning=False):
    self = User(message.author.id)
    pl_name = ""
    if "=" in args:
        [mention, pl_name] = args.split("=", maxsplit=1)
        mention = mention.strip().casefold()
        pl_name = pl_name.strip()
    else:
        mention = args.strip().casefold()
    if mention in self.alias :
        mention = self.alias[mention]
    try:
        other_id = mention.split("<@")[1].split(">")[0]
    except Exception as e:
        await message.channel.send("Could not find this user! Correctly mention a user or use alias.")
        return 0
    other_info = await client.fetch_user(other_id)
    other_name = other_info.display_name 
    other = User(other_id, other_name)
    if not other.playlists_visibility:
        return await message.channel.send("This user has not allowed others to view their playlists!")
    else:
        if pl_name == "": #"view all playlists" mode
            text = ''
            count = 0
            for playlist in other.playlists:
                count += 1
                text += f'{count}. **{playlist}**\n'
            if count == 0:
                return await message.channel.send("❌ This user doesn't have any playlists!")
            return await message.channel.send(text)
        else: #"view this playlist" mode
            if pl_name not in other.playlists:
                return await message.channel.send(
                    f'❌ Cannot find playlist "{pl_name}"!'
                )
            playlist = other.playlists[pl_name]
            if not playlist:
                return await message.channel.send(
                    f'❌ The playlist "{pl_name}" is empty!'
                )
            songs = list(playlist.values())
            total_pages = (len(songs) + 19) // 20
            pages = []
            for page in range(total_pages):
                start = page * 20
                end = start + 20
                text = f"Showing {other.name}'s playlist **{pl_name.strip()}**\n"
                for index, title in enumerate(songs[start:end], start=start + 1):
                    text += f"{index}. {title}\n"
                pages.append(text)
            if total_pages == 1:
                return await message.channel.send(pages[0])
            pagination = PlaylistPaginationView(pages, message.author.id)
            sent_message = await message.channel.send(pages[0], view=pagination)
            pagination.message = sent_message

async def copy_users_playlist(client, message, args, pushing=False, pinning=False):
    self = User(message.author.id)
    pl_name = ""
    pl_alias = "" #defaults to pl_name if not set
    if "=" in args:
        [mention, pl_name_and_alias] = args.split("=", maxsplit=1)
        mention = mention.strip().casefold()
        alias_match = re.search(r"\s+as\s+", pl_name_and_alias, re.IGNORECASE)
        if alias_match:
            pl_name = pl_name_and_alias[:alias_match.start()].strip()
            pl_alias = pl_name_and_alias[alias_match.end():].strip()
        else:
            pl_name = pl_name_and_alias.strip()
            pl_alias = pl_name
    else:
        return await message.channel.send("Invalid syntax! Usage: uwu playlist copy mention = playlist name.")
    if mention in self.alias :
        mention = self.alias[mention]
    try:
        other_id = mention.split("<@")[1].split(">")[0]
    except Exception as e:
        await message.channel.send("Could not find this user! Correctly mention a user or use alias.")
        return 0
    pl_alias = ' '.join(pl_alias.replace(',', ' ').split()) #get rid of commas and double whitespaces if any - 
    #getting rid of commas may create double whitespaces, so this is necessary
    if pl_alias in self.playlists:
        return await message.channel.send(f"You already have a playlist **{pl_alias}**! Delete it or alias it as something else!")
    other_info = await client.fetch_user(other_id)
    other_name = other_info.display_name 
    other = User(other_id, other_name)
    if not other.playlists_visibility:
        return await message.channel.send("This user has not allowed others to view their playlists!")
    else:
        if pl_name not in other.playlists:
            return await message.channel.send(
                f'❌ Cannot find playlist "{pl_name}"!'
            )
        playlist = other.playlists[pl_name]
        if not playlist:
            return await message.channel.send(
                f'❌ The playlist "{pl_name}" is empty!'
            )
        if not self.playlist_create(pl_alias):
            return await message.channel.send(
                '❌ The new playlist name is invalid or already exists.'
            )
        counter = 0
        for song_url in playlist:
            song = {
                "title": playlist[song_url],
                "webpage_url": song_url
            }
            counter += 1
            self.add_to_playlist(pl_alias, song)
        await message.channel.send(f"Created a playlist **{' '.join(pl_alias.replace(',', ' ').split())}** and added {counter} songs!")

async def merge_playlists(client, message, args, pushing=False, pinning=False):
    """Merge two playlists into a new playlist."""
    delete_sources = args.rstrip().casefold().endswith(" --delete-sources")
    if delete_sources:
        args = args.rstrip()[:-len(" --delete-sources")].rstrip()
    match = re.fullmatch(r"\s*(.+?)\s*,\s*(.+?)\s+as\s+(.+?)\s*", args, re.IGNORECASE)
    if not match:
        return await message.channel.send(
            "❌ Invalid syntax! Usage: uwu playlist merge name1, name2 as new_name."
        )

    source_names = [match.group(1).strip(), match.group(2).strip()]
    new_name = match.group(3).strip()
    result = User(message.author.id).playlist_merge(
        source_names, new_name, delete_sources=delete_sources
    )

    if result == "invalid_name":
        return await message.channel.send(
            '❌ The new playlist name cannot contain " as " or the excluded-list delimiter " -".'
        )
    if result == "invalid_sources":
        return await message.channel.send("❌ Specify exactly two source playlists.")
    if result == "missing_source":
        return await message.channel.send("❌ One or both source playlists could not be found.")
    if result == "already_exists":
        return await message.channel.send(f'❌ A playlist named "{new_name}" already exists.')
    if result == "empty_sources":
        return await message.channel.send("❌ Both source playlists are empty.")
    return await message.channel.send(
        f'✅ Created **{new_name}** with {result} unique songs from **{source_names[0]}** and **{source_names[1]}**.'
        + (" Source playlists were deleted." if delete_sources else "")
    )
