"""Interactive now-playing player controls and progress display."""

import asyncio
import time

import discord

from functions.music import music as music_module


PLAYER_MESSAGES = {}
PLAYER_VIEWS = {}
PLAYER_UPDATE_TASKS = {}


def playback_position(guild_id: int) -> float:
    started_at = music_module.playback_started_at.get(guild_id)
    if started_at is None:
        return music_module.playback_start_offsets.get(guild_id, 0.0)

    paused_total = music_module.playback_paused_total.get(guild_id, 0.0)
    paused_at = music_module.playback_paused_at.get(guild_id)
    if paused_at is not None:
        elapsed = paused_at - started_at - paused_total
    else:
        elapsed = time.monotonic() - started_at - paused_total

    return max(
        0.0,
        music_module.playback_start_offsets.get(guild_id, 0.0) + elapsed,
    )


def _format_time(seconds: float) -> str:
    seconds = max(0, int(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def build_player_embed(guild_id: int, song: dict, voice_client) -> discord.Embed:
    duration = song.get("duration")
    position = playback_position(guild_id)
    if isinstance(duration, (int, float)) and duration > 0:
        position = min(position, duration)
        progress = min(1.0, position / duration)
        filled = round(progress * 18)
        bar = "━" * filled + "●" + "─" * (18 - filled)
        timeline = f"{_format_time(position)}  {bar}  {_format_time(duration)}"
    else:
        timeline = f"{_format_time(position)}  •  duration unavailable"

    state = "⏸ Paused" if voice_client and voice_client.is_paused() else "▶ Playing"
    embed = discord.Embed(
        title=song.get("title", "Unknown track"),
        url=song.get("webpage_url"),
        description=f"{state}\n\n`{timeline}`",
        color=discord.Color.from_rgb(242, 190, 211),
    )
    embed.set_author(name="Missu · Now Playing")
    embed.add_field(
        name="Requested by",
        value=f"<@{song['requester_id']}>" if song.get("requester_id") else "Unknown",
        inline=True,
    )
    embed.add_field(
        name="Queue",
        value=str(len(music_module.music_queues.get(guild_id).songs))
        if music_module.music_queues.get(guild_id) else "0",
        inline=True,
    )
    thumbnail = song.get("thumbnail")
    if isinstance(thumbnail, str) and thumbnail.startswith(("https://", "http://")):
        embed.set_thumbnail(url=thumbnail)
    else:
        embed.set_thumbnail(url="https://cdn.jsdelivr.net/gh/twitter/twemoji@14.0.2/assets/72x72/1f3b5.png")
    embed.set_footer(text="Controls: members in the bot's voice channel · fallback icon: Twemoji (CC BY 4.0)")
    return embed


def register_player_message(guild_id: int, message, view) -> None:
    PLAYER_MESSAGES[guild_id] = message
    PLAYER_VIEWS[guild_id] = view
    task = PLAYER_UPDATE_TASKS.get(guild_id)
    if task is None or task.done():
        PLAYER_UPDATE_TASKS[guild_id] = asyncio.create_task(
            _player_update_loop(guild_id)
        )


async def _player_update_loop(guild_id: int) -> None:
    try:
        while guild_id in PLAYER_MESSAGES:
            await asyncio.sleep(3)
            message = PLAYER_MESSAGES.get(guild_id)
            guild = message.guild if message is not None else None
            voice_client = guild.voice_client if guild is not None else None
            queue = music_module.music_queues.get(guild_id)
            if message is None:
                PLAYER_MESSAGES.pop(guild_id, None)
                PLAYER_VIEWS.pop(guild_id, None)
                return

            # Queue state can briefly be empty while playback is being
            # advanced/replaced. The voice client is the source of truth:
            # never retire the player while audio is still playing.
            voice_active = voice_client is not None and (
                voice_client.is_playing() or voice_client.is_paused()
            )
            current_song = queue.current_song if queue is not None else None
            if current_song is None:
                if voice_active:
                    continue
                try:
                    await message.edit(
                        content="Playback has ended.",
                        embed=None,
                        view=None,
                    )
                except discord.HTTPException:
                    pass
                PLAYER_MESSAGES.pop(guild_id, None)
                PLAYER_VIEWS.pop(guild_id, None)
                return

            try:
                if not voice_active:
                    await message.edit(
                        content="Playback is reconnecting...",
                        embed=build_player_embed(guild_id, queue.current_song, voice_client),
                        view=PLAYER_VIEWS.get(guild_id),
                    )
                    continue
                await message.edit(
                    content=None,
                    embed=build_player_embed(guild_id, queue.current_song, voice_client),
                    view=PLAYER_VIEWS.get(guild_id),
                )
            except discord.HTTPException:
                PLAYER_MESSAGES.pop(guild_id, None)
                PLAYER_VIEWS.pop(guild_id, None)
                return
    except asyncio.CancelledError:
        raise
    finally:
        PLAYER_UPDATE_TASKS.pop(guild_id, None)


class PlayerView(discord.ui.View):
    def __init__(self, guild_id: int):
        super().__init__(timeout=3600)
        self.guild_id = guild_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        voice_client = interaction.guild.voice_client if interaction.guild else None
        user_voice = getattr(interaction.user, "voice", None)
        if (
            voice_client is None
            or user_voice is None
            or user_voice.channel is None
            or voice_client.channel.id != user_voice.channel.id
        ):
            await interaction.response.send_message(
                "Join the same voice channel as Missu to use the player controls.",
                ephemeral=True,
            )
            return False
        queue = music_module.music_queues.get(self.guild_id)
        if queue is None or queue.current_song is None:
            await interaction.response.send_message(
                "There is no active track to control.",
                ephemeral=True,
            )
            return False
        return True

    async def _refresh(self, interaction: discord.Interaction, notice: str | None = None):
        queue = music_module.music_queues.get(self.guild_id)
        voice_client = interaction.guild.voice_client
        embed = build_player_embed(self.guild_id, queue.current_song, voice_client)
        await interaction.response.edit_message(
            content=notice,
            embed=embed,
            view=self,
        )

    async def _seek(self, interaction: discord.Interaction, delta: float):
        queue = music_module.music_queues[self.guild_id]
        voice_client = interaction.guild.voice_client
        song = queue.current_song
        duration = song.get("duration")
        target = max(0.0, playback_position(self.guild_id) + delta)
        if isinstance(duration, (int, float)) and duration > 0:
            target = min(target, max(0.0, duration - 1))
        if voice_client is None or not (voice_client.is_playing() or voice_client.is_paused()):
            return await interaction.response.send_message(
                "Playback is not active.", ephemeral=True
            )

        was_paused = voice_client.is_paused()
        voice_client.stop()
        await music_module.play_song(
            voice_client,
            song,
            queue,
            music_module.playback_text_channels.get(self.guild_id, interaction.channel),
            start_offset=target,
            suppress_start_effects=True,
        )
        if was_paused:
            voice_client.pause()
            music_module.playback_paused_at[self.guild_id] = time.monotonic()
        await self._refresh(interaction)

    @discord.ui.button(label="−30s", style=discord.ButtonStyle.secondary, row=0)
    async def back_30(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._seek(interaction, -30)

    @discord.ui.button(label="−10s", style=discord.ButtonStyle.secondary, row=0)
    async def back_10(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._seek(interaction, -10)

    @discord.ui.button(label="Restart", style=discord.ButtonStyle.secondary, row=0)
    async def restart(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._seek(interaction, -playback_position(self.guild_id))

    @discord.ui.button(label="+10s", style=discord.ButtonStyle.secondary, row=0)
    async def forward_10(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._seek(interaction, 10)

    @discord.ui.button(label="+30s", style=discord.ButtonStyle.secondary, row=0)
    async def forward_30(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._seek(interaction, 30)

    @discord.ui.button(label="Pause / Resume", style=discord.ButtonStyle.primary, row=1)
    async def toggle_pause(self, interaction: discord.Interaction, button: discord.ui.Button):
        voice_client = interaction.guild.voice_client
        if voice_client.is_paused():
            voice_client.resume()
            paused_at = music_module.playback_paused_at.pop(self.guild_id, None)
            if paused_at is not None:
                music_module.playback_paused_total[self.guild_id] = (
                    music_module.playback_paused_total.get(self.guild_id, 0.0)
                    + time.monotonic() - paused_at
                )
        elif voice_client.is_playing():
            voice_client.pause()
            music_module.playback_paused_at[self.guild_id] = time.monotonic()
        await self._refresh(interaction)

    @discord.ui.button(label="Skip", style=discord.ButtonStyle.danger, row=1)
    async def skip_track(self, interaction: discord.Interaction, button: discord.ui.Button):
        queue = music_module.music_queues[self.guild_id]
        voice_client = interaction.guild.voice_client
        if voice_client is None or not (voice_client.is_playing() or voice_client.is_paused()):
            return await interaction.response.send_message("Playback is not active.", ephemeral=True)

        # Acknowledge immediately: rating persistence may take longer than
        # Discord's 3-second interaction response window.
        await interaction.response.defer()

        user_id = interaction.user.id
        from classes.user import User
        from functions.music.music import manual_skips

        current_song = queue.current_song
        if current_song and current_song.get("webpage_url"):
            user = User(user_id)
            song_url = current_song["webpage_url"]
            user.add_song_rating(
                song_url,
                -10 if song_url in user.get_all_songs() else -30,
            )
        manual_skips.add(self.guild_id)
        voice_client.stop()
        #await interaction.response.send_message("Skipped.", ephemeral=True)

    @discord.ui.button(label="Queue", style=discord.ButtonStyle.primary, row=1)
    async def show_queue(self, interaction: discord.Interaction, button: discord.ui.Button):
        queue = music_module.music_queues.get(self.guild_id)
        voice_client = interaction.guild.voice_client
        if queue is None or voice_client is None or not (
            voice_client.is_playing() or voice_client.is_paused()
        ):
            return await interaction.response.send_message(
                "Playback is not active.",
                ephemeral=True
            )
        total_songs = len(queue.songs) + (
            1 if queue.current_song is not None else 0
        )
        total_pages = (total_songs + 19) // 20
        if total_pages <= 1:
            return await interaction.response.send_message(
                queue.show(0),
                ephemeral=True
            )
        pagination = music_module.QueuePaginationView(
            queue,
            interaction.user.id,
            total_pages
        )
        await interaction.response.send_message(
            queue.show(0),
            view=pagination,
            ephemeral=True
        )
        pagination.message = await interaction.original_response()
        

    @discord.ui.button(label="Like", emoji="👍", style=discord.ButtonStyle.secondary, row=2)
    async def like_track(self, interaction: discord.Interaction, button: discord.ui.Button):
        from classes.user import User

        song_url = music_module.music_queues[self.guild_id].current_song["webpage_url"]
        User(interaction.user.id).add_song_rating(song_url, 20)
        await interaction.response.send_message(
            "👍 Added a positive rating to this song.",
            ephemeral=True,
        )

    @discord.ui.button(label="Dislike", emoji="👎", style=discord.ButtonStyle.secondary, row=2)
    async def dislike_track(self, interaction: discord.Interaction, button: discord.ui.Button):
        from classes.user import User

        song_url = music_module.music_queues[self.guild_id].current_song["webpage_url"]
        User(interaction.user.id).add_song_rating(song_url, -100)
        await interaction.response.send_message(
            "👎 Added a negative rating to this song.",
            ephemeral=True,
        )

    @discord.ui.button(label="Favlist", emoji="💗", style=discord.ButtonStyle.secondary, row=2)
    async def add_to_favlist(self, interaction: discord.Interaction, button: discord.ui.Button):
        from classes.user import User

        song = music_module.music_queues[self.guild_id].current_song
        result = User(interaction.user.id).add_to_favlist(
            {
                "url": song["webpage_url"],
                "title": song.get("title", "Unknown title"),
            }
        )
        if result == 0:
            return await interaction.response.send_message(
                "💗 This song is already in your favlist.",
                ephemeral=True,
            )
        await interaction.response.send_message(
            "💗 Added the current song to your favlist.",
            ephemeral=True,
        )

async def refresh_player(guild_id: int) -> None:
    message = PLAYER_MESSAGES.get(guild_id)
    if message is None:
        return

    guild = message.guild
    voice_client = guild.voice_client
    queue = music_module.music_queues.get(guild_id)

    if queue is None or queue.current_song is None:
        return

    try:
        await message.edit(
            content=None,
            embed=build_player_embed(
                guild_id,
                queue.current_song,
                voice_client,
            ),
            view=PLAYER_VIEWS.get(guild_id),
        )
    except discord.HTTPException:
        PLAYER_MESSAGES.pop(guild_id, None)
        PLAYER_VIEWS.pop(guild_id, None)