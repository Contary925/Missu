import discord
import asyncio
from classes.queue import Queue
from classes.user import User
from classes.guild import Guild
from functions.cutword import cutword
from functions.music.get_youtube_info import get_youtube_info
from functions.music.select_youtube_song import select_youtube_song
from functions.music.recommendations.recommendations import get_recommendations_for_songs, select_random_songs
from functions.check_confirmation import check_confirmation
import random
import tempfile
from functions.music.watchdog import (
    start_voice_watchdog,
    playback_text_channels,
    voice_recovery_channels,
    voice_disconnect_since,
    voice_retry_at,
    voice_recovery_attempts,
    voice_recovery_offsets,
    voice_recovery_paused,
    recovering_guilds,
    next_playback_generation,
    is_current_generation,
)
from functions.music.playback_lifecycle import playback_lifecycle
from functions.music.session_tracker import (
    begin_playback_session,
    finish_playback_session,
    reconcile_listeners,
)
from functions.music.player import refresh_player
music_queues = {} #warning: this is a global variable!
#it is, however, only being accessed and changed through guild_id keys.
#be careful when mutating it!
manual_skips = playback_lifecycle.manual_skips
# Compatibility aliases for modules that still inspect legacy playback state.
playback_started_at = playback_lifecycle.started_at
playback_start_offsets = playback_lifecycle.start_offsets
playback_paused_at = playback_lifecycle.paused_at
playback_paused_total = playback_lifecycle.paused_total


# Play routes share one interface: (client, message, options).
async def _handle_play_favlist(client, message, options):
    return await play_favlist(
        message,
        shuffle=options["shuffle"],
        pushing=options["pushing"],
        pinning=options["pinning"],
    )


async def _handle_play_recommendations(client, message, options):
    return await play_recommendations(
        message,
        pushing=options["pushing"],
        pinning=options["pinning"],
        shuffle=options["shuffle"],
        query=options["query"],
        temperature=options["temperature"],
    )


async def _handle_play_random(client, message, options):
    return await play_random_songs(
        message,
        pushing=options["pushing"],
        pinning=options["pinning"],
        shuffle=options["shuffle"],
        temperature=options["temperature"],
    )


async def _handle_play_everything(client, message, options):
    query = options["query"].strip()
    excluded = query.split(maxsplit=1)[1] if len(query.split(maxsplit=1)) > 1 else ""
    return await play_all_saved_songs(
        client,
        message,
        excluded=excluded,
        shuffle=options["shuffle"],
        pushing=options["pushing"],
        pinning=options["pinning"],
    )


async def _handle_play_search(client, message, options):
    query = options["query"].strip()
    process_message = None

    queue, _, ok = await middlewareQueueAction(message)
    if not ok:
        return

    if options["select"]:
        process_message, songs = await select_youtube_song(
            client,
            message,
            query,
            options["select_limit"],
        )
        if not songs:
            return
    elif query.strip() == "np":
        songs = [queue.current_song]
        if songs == [None]:
            return await message.channel.send("❌ Nothing is currently playing!")
    else:
        if not Guild(message.guild.id).get_voice_silent():
            process_message = await message.channel.send("Searching for your song...")
        songs = await get_youtube_info(query)

    if not songs:
        await message.channel.send(
            f"❌ Couldn't find anything for **{query}**."
        )
        if process_message:
            await process_message.delete()
        return

    await add_and_play(
        message,
        songs,
        process_message,
        options["shuffle"],
        options["pushing"],
        options["pinning"],
    )


HANDLERS = {
    "favlist": _handle_play_favlist,
    "recommendations": _handle_play_recommendations,
    "random": _handle_play_random,
    "everything": _handle_play_everything,
    "search": _handle_play_search,
}

import re
TEMPERATURE_PATTERN = re.compile(
    r"(?<!\S)-t(?:[ \t]+(\S+))?(?!\S)"
)

async def play(client, message, content, pushing=False, pinning=False, shuffle=False, temperature=25):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()

    # Parse temperature option.
    temperature_match = TEMPERATURE_PATTERN.search(content)

    if temperature_match:
        raw_temperature = temperature_match.group(1)

        if raw_temperature is None or not raw_temperature.isdigit():
            return await message.channel.send(
                "❌ Temperature must be an integer between 0 and 100."
            )

        temperature = int(raw_temperature)

        if not 0 <= temperature <= 100:
            return await message.channel.send(
                "❌ Temperature must be an integer between 0 and 100."
            )

        content = (
            content[:temperature_match.start()]
            + content[temperature_match.end():]
        ).strip()

    # Parse shuffle option independently of its position.
    shuffle_match = re.search(r"(?<!\S)-s(?!\S)", content)

    if shuffle_match:
        shuffle = True
        content = (
            content[:shuffle_match.start()]
            + content[shuffle_match.end():]
        ).strip()

    select = "-select" in content.casefold()
    select_limit = 5
    if select:
        query_lower, raw_select_limit = content.casefold().split("-select", maxsplit=1)
        content = content[:len(query_lower)].strip()
        raw_select_limit = raw_select_limit.strip()
        if raw_select_limit.isdigit():
            select_limit = max(1, min(10, int(raw_select_limit)))

    options = {
        "query": content,
        "shuffle": shuffle,
        "select": select,
        "select_limit": select_limit,
        "pushing": pushing,
        "pinning": pinning,
        "temperature": temperature,
    }

    if content == "favlist":
        route = "favlist"
    elif content == "recommendations" or content == "recs":
        route = "recommendations"
        options["query"]=""
    elif content.startswith("recommendations"+" "):
        route = "recommendations"
        options["query"]=content[15:].strip()
    elif content.startswith("recs"+" "):
        route = "recommendations"
        options["query"]=content[4:].strip()
    elif content == "random":
        route = "random"
    elif content.strip().casefold().startswith("everything") or content.strip().startswith("all"):
        route = "everything"
    else:
        route = "search"

    return await HANDLERS[route](client, message, options)

async def skip(client, message, auto=False):
    if (not auto) and Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    log_voice_state("before command", message.guild.voice_client)
    queue, voice_client, ok = await middlewareQueueAction(message)
    if not ok:
        return
    if (not auto) and (not Guild(message.guild.id).get_voice_silent()):
        await message.channel.send("Skipping...")
    user = User(message.author.id)
    guild_id = message.guild.id
    if voice_client.is_playing() or voice_client.is_paused():
        if not auto:
            #The song was manually skipped by the user, which reduces ratings.
            #The penalty depends on if this is a song saved by them previously
            #Or something they got recommended/listening to from someone else's queue.
            #-30 = after 2 skips like this, the song will never appear in recommendations again.
            song_url = queue.current_song["webpage_url"]
            match song_url in user.get_all_songs():
                case True:
                    user.add_song_rating(song_url, -10)
                case False:
                    user.add_song_rating(song_url, -30)
        manual_skips.add(guild_id)
        playback_lifecycle.stop_source(voice_client, "ADVANCING")
        reconcile_listeners(message.guild)

async def dislike(client, message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    queue, _, ok = await middlewareQueueAction(message)
    if not ok:
        return
    user = User(message.author.id)
    user.add_song_rating(queue.current_song["webpage_url"], -100)
    if not Guild(message.guild.id).get_voice_silent():
        await message.channel.send("Song ratings reduced.")

async def like(client, message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    queue, _, ok = await middlewareQueueAction(message)
    if not ok:
        return
    user = User(message.author.id)
    user.add_song_rating(queue.current_song["webpage_url"], 20) #disliked songs are practically gone; liked songs stay for good,
    #and they shouldn't completely dominate the recommendation seeds over other saved songs.
    if not Guild(message.guild.id).get_voice_silent():
        await message.channel.send("Song ratings increased!")

async def stop(client, message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    #This function does a lower level clean-up so it does not use the middleware
    log_voice_state("before command", message.guild.voice_client)
    guild_id = message.guild.id
    voice_client = message.guild.voice_client
    queue = music_queues.get(guild_id)
    session_exists = (
        voice_client is not None
        or queue is not None
        or guild_id in recovering_guilds
        or guild_id in voice_recovery_channels
        or playback_lifecycle.state(guild_id) != "IDLE"
    )
    if not session_exists:
        await message.channel.send("❌ Currently not playing anything!")
        return
    # Invalidate all pending playback and recovery operations.
    playback_lifecycle.invalidate(guild_id)
    playback_lifecycle.set_state(guild_id, "STOPPING")
    manual_skips.discard(guild_id)
    if not Guild(message.guild.id).get_voice_silent():
        await message.channel.send("Stopping...")
    voice_client = message.guild.voice_client
    finish_playback_session(guild_id, "stopped")
    if voice_client is not None:
        await voice_client.disconnect(force=True)
    voice_recovery_channels.pop(guild_id, None)
    voice_disconnect_since.pop(guild_id, None)
    voice_retry_at.pop(guild_id, None)
    voice_recovery_attempts.pop(guild_id, None)
    voice_recovery_offsets.pop(guild_id, None)
    voice_recovery_paused.pop(guild_id, None)
    music_queues.pop(guild_id, None)
    playback_lifecycle.clear_session_metadata(guild_id)

class QueuePaginationView(discord.ui.View):
    def __init__(self, queue, owner_id, total_pages):
        super().__init__(timeout=60)
        self.queue = queue
        self.owner_id = owner_id
        self.total_pages = total_pages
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
        self.current_page = (self.current_page - 1) % self.total_pages
        await interaction.response.edit_message(
            content=self.queue.show(self.current_page),
            view=self,
        )

    @discord.ui.button(label="➡️", style=discord.ButtonStyle.secondary)
    async def next_page(self, interaction, button):
        self.current_page = (self.current_page + 1) % self.total_pages
        await interaction.response.edit_message(
            content=self.queue.show(self.current_page),
            view=self,
        )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass


async def queue(client, message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    queue, _, ok = await middlewareQueueAction(message)
    if not ok:
        return
    if content.startswith('remove'):
        content = cutword(content, 'remove').strip()
        match content:
            case 'last':
                index = 'last'
            case _:
                if not content.isdigit():
                    return
                index = int(content)
        if index == 'last':
            index = len(queue.songs)+1
        if index < 1:
            return await message.channel.send(f"❌ Incorrect index!")
        if len(queue.songs)+1 < index:
            return await message.channel.send(f"❌ No song number **{index}** in the queue!")
        if index == 1:
            return await message.channel.send(f"❌ This song is already playing! You can use a skip command if you want to skip it.")
        queue.songs.pop(index-2)
        if not Guild(message.guild.id).get_voice_silent():
            await message.channel.send(f"✅ Removed song number **{index}** from the queue!")
        return
    page = 0
    total_songs = len(queue.songs) + (1 if queue.current_song is not None else 0)
    total_pages = (total_songs + 19) // 20
    if total_pages <= 1:
        return await message.channel.send(queue.show(page))

    pagination = QueuePaginationView(queue, message.author.id, total_pages)
    sent_message = await message.channel.send(
        queue.show(page),
        view=pagination,
    )
    pagination.message = sent_message

async def pause(client, message):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    log_voice_state("before command", message.guild.voice_client)
    _, voice_client, ok = await middlewareQueueAction(message)
    if not ok:
        return
    if voice_client.is_playing():
        voice_client.pause()
        playback_lifecycle.pause(message.guild.id)
        reconcile_listeners(message.guild)
    if not Guild(message.guild.id).get_voice_silent():
        await message.channel.send("✅ Paused.")

async def resume(client, message):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    log_voice_state("before command", message.guild.voice_client)
    _, voice_client, ok = await middlewareQueueAction(message)
    if not ok:
        return
    if voice_client.is_paused():
        voice_client.resume()
        playback_lifecycle.resume(message.guild.id)
        reconcile_listeners(message.guild)
    if not Guild(message.guild.id).get_voice_silent():
        await message.channel.send("✅ Resuming.")

async def shuffle(client, message):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    queue, _, ok = await middlewareQueueAction(message)
    if not ok:
        return
    queue.shuffle()
    if not Guild(message.guild.id).get_voice_silent():
        return await message.channel.send("✅ Shuffled successfully!")

async def push(client, message, content, auto=False, shuffle=False):
    if (not auto) and Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    if content.isdigit():
        index = int(content)
    else:
        match content:
            case 'last':
                index = 'last'
            case _:
                if auto:
                    return False
                await play(client, message, content, pushing=True, shuffle=shuffle)
                return True
    queue, _, ok = await middlewareQueueAction(message)
    if not ok:
        return False
    if index == 'last':
        index = len(queue.songs)+1
    if index < 1:
        await message.channel.send(f"❌ Incorrect index!")
        return False
    if len(queue.songs)+1 < index:
        await message.channel.send(f"❌ No song number **{index}** in the queue!")
        return False
    if index == 2 and not auto:
        await message.channel.send(f"❌ Song number **{index}** is already playing next!")
        return False
    if index == 1:
        await message.channel.send(f"❌ This song is already playing!")
        return False
    queue.push(index)
    if not auto and not Guild(message.guild.id).get_voice_silent():
        await message.channel.send(f"✅ Pushed song number {index} to play next!")
        return True
    return True

async def playnum(client, message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    pushed = await push(client, message, content, auto=True)
    if pushed:
        await skip(client, message, auto=True)

async def middlewareQueueAction(message, force_connection = True):
    author_voice = getattr(message.author, "voice", None)
    channel = getattr(author_voice, "channel", None)
    if force_connection and channel is None:
        await message.channel.send(
            "❌ You must be in a voice channel to use this command!"
        )
        return None, None, False
    guild_id = message.guild.id
    voice_client = message.guild.voice_client
    if voice_client is not None:
        operation_generation = playback_lifecycle.generation(guild_id)
        if (
            force_connection
            and channel is not None
            and voice_client.channel != channel
        ):
            await voice_client.move_to(channel)
            reconcile_listeners(message.guild)
        if not playback_lifecycle.is_current(guild_id, operation_generation):
            return None, None, False
    elif force_connection:
        operation_generation = playback_lifecycle.next_generation(guild_id)
        playback_lifecycle.set_state(guild_id, "CONNECTING")
        try:
            voice_client = await channel.connect()
        except Exception:
            if playback_lifecycle.is_current(guild_id, operation_generation):
                playback_lifecycle.set_state(guild_id, "IDLE")
            raise
        if not playback_lifecycle.is_current(guild_id, operation_generation):
            await voice_client.disconnect(force=True)
            return None, None, False
        playback_lifecycle.set_state(guild_id, "READY")
    queue = music_queues.setdefault(guild_id, Queue())
    return queue, voice_client, True

async def restart(client, message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    queue, voice_client, ok = await middlewareQueueAction(message)
    if not ok:
        return
    if queue.current_song is None:
        return await message.channel.send("❌ Nothing is currently playing!")
    user = User(message.author.id)
    song = queue.current_song
    was_paused = voice_client.is_paused()
    user.add_song_rating(song["webpage_url"], 5)
    # Invalidate the old FFmpeg callback before stop() can schedule it.
    playback_lifecycle.stop_source(
        voice_client,
        "REPLACING",
        invalidate=True,
    )
    await play_song(
        voice_client,
        song,
        queue,
        playback_lifecycle.text_channel(message.guild.id) or message.channel,
        start_offset=0,
        suppress_start_effects=True,
        preserve_session=True,
        start_paused=was_paused,
    )
    await refresh_player(message.guild.id)
    
class FavlistPaginationView(discord.ui.View):
    def __init__(self, user, owner_id, total_pages):
        super().__init__(timeout=60)
        self.user = user
        self.owner_id = owner_id
        self.total_pages = total_pages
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
        self.current_page = (self.current_page - 1) % self.total_pages
        await interaction.response.edit_message(
            content=self.user.show_favlist(self.current_page),
            view=self,
        )

    @discord.ui.button(label="➡️", style=discord.ButtonStyle.secondary)
    async def next_page(self, interaction, button):
        self.current_page = (self.current_page + 1) % self.total_pages
        await interaction.response.edit_message(
            content=self.user.show_favlist(self.current_page),
            view=self,
        )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass


async def favlist(client, message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    match content:
        case '':
            user = User(message.author.id)
            total_pages = (len(user.favlist) + 19) // 20
            if total_pages <= 1:
                return await message.channel.send(user.show_favlist(0))
            pagination = FavlistPaginationView(user, message.author.id, total_pages)
            sent_message = await message.channel.send(
                user.show_favlist(0),
                view=pagination,
            )
            pagination.message = sent_message
        case 'clear':
            user = User(message.author.id)
            user.clear_favlist()
            return await message.channel.send('✅ Favlist cleared!')
    if content.startswith('add'):
        await add_to_favlist(message, cutword(content, 'add'))
    if content.startswith('remove'):
        await remove_from_favlist(message, cutword(content, 'remove'))
    if content.startswith('browse'):
        await view_users_favlist(client, message, cutword(content, 'browse'))

async def add_to_favlist(message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    if content.strip() == 'np':
        queue, _, ok = await middlewareQueueAction(message)
        if not ok:
            return
        songs = [queue.current_song]
        if songs == [None]:
            return await message.channel.send('❌ Nothing is currently playing!')
    else:
        if not Guild(message.guild.id).get_voice_silent():
            await message.channel.send("Searching for your song...")
        songs = await get_youtube_info(content)
    if not songs:
        await message.channel.send(
            f"❌ Couldn't find anything for **{content}**."
        )
        return
    song = songs[0]
    user = User(message.author.id)
    match user.add_to_favlist(
        {
            "url": song["webpage_url"],
            "title": song["title"]
        }
    ):
        case 0:
            return await message.channel.send('❌ The song is already in your favlist!')
        case 1:
            if not Guild(message.guild.id).get_voice_silent():
                await message.channel.send(f'✅ Added song **{song["title"].replace('*', '\\*')}** to your favlist!')
            return

async def remove_from_favlist(message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    if not content.isdigit():
        return await message.channel.send("❌ Incorrect index! Specify the index of the song in favlist which you want to remove.")
    index = int(content)
    user = User(message.author.id)
    removed = user.remove_from_favlist(index)
    match removed:
        case 'Song with index not found':
            return await message.channel.send("❌ Song with the specified index was not found!")
        case _:
            if not Guild(message.guild.id).get_voice_silent():
                await message.channel.send(f"✅ Removed the song **{removed}** from your favlist!")
            return
    
async def play_favlist(message, shuffle=False, pushing=False, pinning=False, content=""):
    # Direct legacy alias (playfav / play favlist) reaches this handler,
    # so consume its -s flag here as well as in the shared play router.
    if content.casefold().strip().endswith("-s"):
        shuffle = True
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        try:
            await message.delete()
        except Exception:
            pass
    _, _, ok = await middlewareQueueAction(message)
    if not ok:
        return
    user = User(message.author.id)
    favlist = user.favlist
    if favlist == {}:
        return await message.channel.send('❌ Your favlist is empty!')
    process_message = None
    if (
        not Guild(message.guild.id).get_voice_silent()
        or getattr(message, "is_interaction", False)
    ):
        process_message = await message.channel.send('Processing songs in background...')
    songs = []
    for song_url in favlist:
        songs.append({
            "title": favlist[song_url],
            "webpage_url": song_url 
        })
    await add_and_play(message, songs, process_message, shuffle, pushing, pinning)

async def repeat(message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    queue, voice_client, ok = await middlewareQueueAction(message)
    if not ok:
        return
    if queue.current_song is None:
        return await message.channel.send("❌ Nothing is currently playing!")
    count = int(content) if content.strip().isdigit() and int(content) !=0 else 1
    if count > 10:
        await message.channel.send("Slow down a little...")
        count = 10
    user = User(message.author.id)
    user.add_song_rating(queue.current_song["webpage_url"], 5)
    for _ in range(count):
        queue.repeat_current()
    if Guild(message.guild.id).get_voice_silent():
        return
    match count:
        case 1:
            return await message.channel.send("✅ The current song will play once again!")
        case _:
            return await message.channel.send(f"✅ The current song will play {count} more times!")

#helper functions

async def play_song(voice_client, song, queue, text_channel, refresh_attempted=False, start_offset=0, suppress_start_effects=False, preserve_session=False, start_paused=False):
    if not song:
        generation = playback_lifecycle.generation(voice_client.guild.id)
        loop = asyncio.get_running_loop()
        asyncio.run_coroutine_threadsafe(
            handle_song_finished(voice_client, queue, text_channel, generation=generation),
            loop
        )
        return
    guild_id = voice_client.guild.id
    if not preserve_session and (voice_client.is_playing() or voice_client.is_paused()):
        print(
            f"[MUSIC] Refusing duplicate source start in guild {guild_id}; "
            "the voice client is already active"
        )
        return
    guild = Guild(guild_id)
    volume = guild.get_voice_volume()
    silent = guild.get_voice_silent()
    req_id = song.get("requester_id", None)
    if req_id:
        user = User(req_id)
    playback_lifecycle.set_text_channel(guild_id, text_channel)
    generation = playback_lifecycle.begin_track(guild_id, start_offset)
    begin_playback_session(
        guild_id,
        song,
        req_id,
        preserve_session=preserve_session,
    )
    user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    seek_option = f'-ss {max(0.0, float(start_offset)):.3f} ' if start_offset > 0 else ''
    FFMPEG_OPTIONS = {
        'before_options': (
            seek_option + '-reconnect 1 '
            '-reconnect_streamed 1 '
            '-reconnect_delay_max 5 '
            f'-headers "User-Agent: {user_agent}\r\n" '
            '-rw_timeout 5000000 '
            '-max_delay 500000 '
            '-rtbufsize 15M'
        ),
        'options': (
            '-vn '
            '-b:a 192k '
        )
    }
    stderr_file = tempfile.TemporaryFile(mode="w+t", encoding="utf-8")
    try:
        source = discord.PCMVolumeTransformer(
            discord.FFmpegPCMAudio(
                song["url"],
                stderr=stderr_file,
                **FFMPEG_OPTIONS
            ),
            volume=volume
        )
    except Exception as e:
        stderr_file.close()
        print(f"Buffer initialization error: {e}")
        await text_channel.send(f"Error: {e}")

        loop = asyncio.get_running_loop()
        asyncio.run_coroutine_threadsafe(
            handle_song_finished(
                voice_client,
                queue,
                text_channel,
                generation=generation,
                playback_error=True,
            ),
            loop
        )
        return
    loop = asyncio.get_running_loop()
    def playback_finished(error):
        if error:
            print(f"Playback error: {error}")
        # Read FFmpeg diagnostics after the process has finished.
        stderr_file.flush()
        stderr_file.seek(0)
        ffmpeg_output = stderr_file.read()
        stderr_file.close()
        asyncio.run_coroutine_threadsafe(
            handle_song_finished(
                voice_client,
                queue,
                text_channel,
                song,
                ffmpeg_output,
                refresh_attempted,
                generation,
                playback_error=error is not None,
            ),
            loop
        )
    try:
        started = playback_lifecycle.start_source(
            voice_client,
            source,
            playback_finished,
            generation,
        )
    except Exception:
        stderr_file.close()
        if not finish_playback_session(guild_id, "error"):
            playback_lifecycle.clear_playback_session_id(guild_id)
        raise
    if not started:
        stderr_file.close()
        return
    if start_paused:
        voice_client.pause()
        playback_lifecycle.pause(guild_id)
    reconcile_listeners(voice_client.guild)
    if req_id and not refresh_attempted and not suppress_start_effects:
        user.add_song_rating(song["webpage_url"], 10)
    if not refresh_attempted and not silent and not suppress_start_effects:
        await text_channel.send(
            f"Playing **{song.get('title', 'Unknown Title').replace('*', '\\*')}**"
        )

async def handle_song_finished(
    voice_client,
    queue,
    text_channel,
    song=None,
    ffmpeg_output="",
    refresh_attempted=False,
    generation=None,
    playback_error=False,
):
    guild_id = voice_client.guild.id
    if generation is None:
        generation = playback_lifecycle.generation(guild_id)
    if not playback_lifecycle.claim_completion(guild_id, generation):
        print(f"[MUSIC] Ignoring stale or duplicate playback callback for guild {guild_id}")
        return
    # A user explicitly requested a skip.
    was_skipped = guild_id in manual_skips
    if was_skipped:
        manual_skips.discard(guild_id)
    # Detect an expired or otherwise rejected YouTube stream URL.
    elif "403 Forbidden" in ffmpeg_output:
        if not refresh_attempted and song and song.get("webpage_url"):
            playback_lifecycle.set_state(guild_id, "REPLACING")
            print(f"HTTP 403 detected for: {song.get('title')}")
            try:
                refreshed = await get_youtube_info(song["webpage_url"])
                if generation is not None and not playback_lifecycle.is_current(guild_id, generation):
                    print(f"[MUSIC] Playback generation changed during URL refresh")
                    return
            except Exception as e:
                print(f"Failed to refresh YouTube URL: {e}")
                refreshed = []
            if refreshed and refreshed[0].get("url"):
                song["url"] = refreshed[0]["url"]
                print(f"Successfully refreshed URL for: {song.get('title')}")
                await play_song(
                    voice_client,
                    song,
                    queue,
                    text_channel,
                    refresh_attempted=True,
                    preserve_session=True,
                )
                return
        # Refresh failed or the refreshed URL also returned 403.
        playback_error = True
        print(f"Unable to recover playback for: {song.get('title') if song else 'Unknown'}")
        await text_channel.send(
            "❌ Couldn't refresh the audio stream. Skipping this song."
        )
    if generation is not None and not playback_lifecycle.is_current(guild_id, generation):
        return
    if not finish_playback_session(
        guild_id,
        "skipped" if was_skipped else "error" if playback_error else "finished",
    ):
        playback_lifecycle.clear_playback_session_id(guild_id)
    # A completion callback owns this transition until the next source starts.
    playback_lifecycle.set_state(guild_id, "ADVANCING")
    next_song = queue.next()
    if next_song is None:
        playback_lifecycle.set_state(guild_id, "DRAINING")
        queue.current_song = None
        playback_lifecycle.clear_session_metadata(guild_id)
        if not Guild(text_channel.guild.id).get_voice_silent():
            await text_channel.send("Leaving the voice channel.")
        await voice_client.disconnect()
        return
    queue.set_current(next_song)
    await play_song(
        voice_client,
        next_song,
        queue,
        text_channel,
    )
    await refresh_player(guild_id)

async def get_all_songs(user_id, excluded=[]):
    songs = []
    user = User(user_id)
    for song_url in user.favlist:
        song = {
            'title': user.favlist[song_url],
            'webpage_url': song_url
        }
        songs.append(song)
    for playlist in sorted(user.playlists, key=len, reverse=True):
        if playlist in excluded:
            continue
        for song_url in user.playlists[playlist]:
            song = {
                'title': user.playlists[playlist][song_url],
                'webpage_url': song_url
            }
            songs.append(song)
    return songs

async def now_playing(client, message, content):
    if (
        Guild(message.guild.id).get_voice_silent()
        and not getattr(message, "is_interaction", False)
        and message.channel.permissions_for(message.guild.me).manage_messages
    ):
        await message.delete()
    queue, voice_client, ok = await middlewareQueueAction(
        message,
        force_connection=False,
    )
    if not ok:
        return
    song = queue.current_song
    if song is None or voice_client is None or not (
        voice_client.is_playing() or voice_client.is_paused()
    ):
        return await message.channel.send("❌ Nothing is currently playing!")

    from functions.music.player import PlayerView, build_player_embed, register_player_message

    view = PlayerView(message.guild.id)
    embed = build_player_embed(message.guild.id, song, voice_client)
    from functions.music.player import PLAYER_MESSAGES
    previous_message = PLAYER_MESSAGES.get(message.guild.id)
    if previous_message is not None:
        try:
            await previous_message.delete()
        except discord.HTTPException:
            # The old player may already have been removed or become inaccessible.
            pass

    # A new invocation always creates the player at the invocation location.
    # This keeps the single-player-per-guild policy without making users hunt
    # for an older player message elsewhere in the server.
    sent_message = await message.channel.send(embed=embed, view=view)
    register_player_message(message.guild.id, sent_message, view)
    return sent_message

async def view_users_favlist(client, message, mention):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    self = User(message.author.id)
    mention = mention.strip().casefold()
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
        if other.favlist == {}:
            return await message.channel.send("This user's favlist is empty!")
        total_pages = (len(other.favlist) + 19) // 20
        if total_pages <= 1:
            return await message.channel.send(other.show_favlist(0))
        pagination = FavlistPaginationView(other, message.author.id, total_pages)
        sent_message = await message.channel.send(
            other.show_favlist(0),
            view=pagination,
        )
        pagination.message = sent_message

async def pin(client, message, content, shuffle=False):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    if content.isdigit():
        index = int(content)
    else:
        match content:
            case 'last':
                index = 'last'
            case _:
                return await play(client, message, content, pushing=True, pinning=True, shuffle=shuffle)
    queue, _, ok = await middlewareQueueAction(message)
    if not ok:
        return
    if index == 'last':
        index = len(queue.songs)+1
    if index < 1:
        return await message.channel.send(f"❌ Incorrect index!")
    if len(queue.songs)+1 < index:
        return await message.channel.send(f"❌ No song number **{index}** in the queue!")
    if index == 1:
        return await message.channel.send(f"❌ This song is already playing!")
    queue.pin(index)
    queue.push(index)
    if not Guild(message.guild.id).get_voice_silent():
        return await message.channel.send(f"✅ Pinned song number {index}!")

async def unpin(client, message, content):
    if Guild(message.guild.id).get_voice_silent() and message.channel.permissions_for(message.guild.me).manage_messages:
        await message.delete()
    if content.isdigit():
        index = int(content)
    else:
        match content:
            case 'last':
                index = 'last'
            case _:
                return await message.channel.send("Usage: uwu unpin [song index in queue]")
    queue, _, ok = await middlewareQueueAction(message)
    if not ok:
        return
    if index == 'last':
        index = len(queue.songs)+1
    if index < 1:
        return await message.channel.send(f"❌ Incorrect index!")
    if len(queue.songs)+1 < index:
        return await message.channel.send(f"❌ No song number **{index}** in the queue!")
    if index == 1:
        return await message.channel.send(f"❌ This song is already playing!")
    queue.unpin(index)
    if not Guild(message.guild.id).get_voice_silent():
        return await message.channel.send(f"✅ Unpinned song number {index}!")

async def play_all_saved_songs(client, message, excluded="", shuffle=False, pushing=False, pinning=False):
    if excluded != "":
        excluded = [part.strip() for part in excluded.split('-') if part.strip()]
    songs = await get_all_songs(message.author.id, excluded)
    if Guild(message.guild.id).get_voice_silent():
        await add_and_play(message, songs, None, shuffle, pushing, pinning)
        return
    process_message = await message.channel.send(f'Unleash the chaos? This will be **{len(songs)} songs.**')
    if not await check_confirmation(message, client, process_message):
        await process_message.delete()
        return
    await add_and_play(message, songs, process_message, shuffle, pushing, pinning)

async def play_recommendations(message, pushing, pinning, shuffle, query="", temperature=25):
    _, _, ok = await middlewareQueueAction(message)
    if not ok:
        return
    user = User(message.author.id)
    songs=[]
    if query:
        requested_playlists = [part.strip() for part in query.split(',') if part.strip()]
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
        for playlist in playlists:
            for song_url in playlist:
                songs.append({
                    "title": playlist[song_url],
                    "webpage_url": song_url 
                })
    else:
        songs = await get_all_songs(message.author.id)
    silent = Guild(message.guild.id).get_voice_silent()
    recommendations = await get_recommendations_for_songs(songs, message, no_fallback=True if query else False, temperature=temperature)
    if len(recommendations) == 0:
        return await message.channel.send("❌ Unable to find recommendations. Please try again later.")
    process_message = None
    if not silent or getattr(message, "is_interaction", False):
        process_message = await message.channel.send('Processing songs in background...')
    await add_and_play(message, recommendations, process_message, shuffle, pushing, pinning)

async def play_random_songs(message, pushing=False, pinning=False, shuffle=False, temperature=25):
    _, _, ok = await middlewareQueueAction(message)
    if not ok:
        return
    silent = Guild(message.guild.id).get_voice_silent()
    all_songs = await get_all_songs(message.author.id)
    songs = select_random_songs(all_songs, message.author.id, temperature)
    if len(songs) == 0:
        return await message.channel.send("❌ Unable to select songs.")
    process_message = None
    if not silent or getattr(message, "is_interaction", False):
        process_message = await message.channel.send('Processing songs in background...')
    await add_and_play(message, songs, process_message, shuffle, pushing, pinning)


#a DRY helper to play songs
async def add_and_play(message, songs, process_message=None, shuffle=False, pushing=False, pinning=False):
    queue, voice_client, ok = await middlewareQueueAction(message)
    if not ok:
        return
    if shuffle:
        random.shuffle(songs)
    counter = 0
    added_songs = []
    user = User(message.author.id)
    for song in songs:
        if process_message:
            await process_message.edit(content=f'Processing songs in background... {counter+1}/{len(songs)}')
        if not song.get('url'):
            result = await get_youtube_info(song['webpage_url'])
            if not result:
                await message.channel.send(f"❌ The song **{song['title']}** is unavailable.")
                continue
            song = result[0]
        song = song.copy() #prevents mutating the original song's author
        song["requester_id"] = message.author.id
        user.add_song_rating(song["webpage_url"], 1)
        if pinning:
            song["pinned"] = True
        if pushing or pinning: #pinning new songs means pushing them too!
            queue.insert(counter, song)    
        else:
            queue.add(song)
        added_songs.append(song)
        counter += 1 
        if voice_client.is_playing() or voice_client.is_paused():
            continue
        next_song = queue.next()
        queue.set_current(next_song)
        await play_song(
            voice_client,
            next_song,
            queue,
            message.channel,
        )
    if counter == 0:
        await message.channel.send("❌ Couldn't add any songs.")
        return
    if not Guild(message.guild.id).get_voice_silent():
        if counter == 1:
            await message.channel.send(f"✅ Added **{added_songs[0]['title'].replace('*', '\\*')}** to the queue.")
        else:
            await message.channel.send(f"✅ Added **{counter} songs** to the queue.")
    if process_message:
        if (
            Guild(message.guild.id).get_voice_silent()
            and getattr(message, "is_interaction", False)
        ):
            if counter == 1:
                final_status = (
                    f"✅ Added **{added_songs[0]['title'].replace('*', '\\*')}** to the queue."
                )
            else:
                final_status = f"✅ Added **{counter} songs** to the queue."
            await process_message.edit(content=final_status)
        else:
            await process_message.delete()
    if voice_client.is_playing() or voice_client.is_paused():
            return
    next_song = queue.next()
    queue.set_current(next_song)
    await play_song(
        voice_client,
        next_song,
        queue,
        message.channel,
    )

#debug helper
def log_voice_state(label, voice_client):
    if voice_client is None:
        print(f"[VOICE] {label}: VoiceClient is None")
        return
    try:
        print(
            f"[VOICE] {label}: "
            f"connected={voice_client.is_connected()}, "
            f"playing={voice_client.is_playing()}, "
            f"paused={voice_client.is_paused()}, "
            f"latency={voice_client.latency}, "
            f"average_latency={voice_client.average_latency}, "
            f"channel={voice_client.channel}"
        )
    except Exception as e:
        print(f"[VOICE] {label}: diagnostic error: {e}")