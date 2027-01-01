import asyncio
import functions.music
from functions.music.playback_lifecycle import playback_lifecycle
from functions.music.session_tracker import (
    close_listening_intervals,
    reconcile_listeners,
)

recovery_locks = {}
recovering_guilds = set()
voice_disconnect_since = {}
voice_retry_at = {}
voice_recovery_attempts = {}
voice_watchdog_task = None
voice_recovery_channels = {}
# Preserve the track position from the first detected outage across retries.
voice_recovery_offsets = {}
voice_recovery_paused = {}
# Compatibility aliases; lifecycle is the single owner of these mappings.
playback_generations = playback_lifecycle.generations
playback_text_channels = playback_lifecycle.text_channels

#reconnection helpers

def next_playback_generation(guild_id):
    return playback_lifecycle.next_generation(guild_id)


def is_current_generation(guild_id, generation):
    return playback_lifecycle.is_current(guild_id, generation)


def remember_voice_channel(guild, channel):
    """Retain the last channel when Discord removes a disconnected VoiceClient."""
    if channel is None:
        return
    guild_id = guild.id
    queue = functions.music.music.music_queues.get(guild_id)
    if queue is None or queue.current_song is None:
        return
    if playback_lifecycle.state(guild_id) in {"IDLE", "STOPPING", "DRAINING"}:
        return
    voice_recovery_channels[guild_id] = channel


def remember_voice_recovery_state(guild_id):
    """Freeze the playback position and pause state on the first outage."""
    if guild_id in voice_recovery_offsets:
        return

    from functions.music.player import playback_position

    voice_recovery_offsets[guild_id] = playback_position(guild_id)
    voice_recovery_paused[guild_id] = (
        playback_lifecycle.state(guild_id) == "PAUSED"
    )


async def recover_voice_connection(guild):
    guild_id = guild.id
    lock = recovery_locks.setdefault(guild_id, asyncio.Lock())

    async with lock:
        voice_client = guild.voice_client

        channel = (
            voice_client.channel
            if voice_client is not None
            else voice_recovery_channels.get(guild_id)
        )

        if channel is None:
            print(f"[VOICE] Cannot recover guild {guild_id}: channel is unknown")
            return False

        if voice_client is not None and voice_client.is_connected():
            return True

        queue = functions.music.music.music_queues.get(guild_id)
        current_song = queue.current_song if queue else None
        was_paused = voice_recovery_paused.get(
            guild_id,
            playback_lifecycle.state(guild_id) == "PAUSED",
        )
        text_channel = playback_lifecycle.text_channel(guild_id)
        resume_offset = voice_recovery_offsets.get(guild_id, 0.0)
        if current_song is not None:
            remember_voice_recovery_state(guild_id)
            resume_offset = voice_recovery_offsets[guild_id]
            was_paused = voice_recovery_paused[guild_id]

        if current_song is not None and text_channel is None:
            print(f"[VOICE] Cannot recover guild {guild_id}: text channel is unknown")
            return False

        voice_recovery_channels[guild_id] = channel

        generation = playback_lifecycle.invalidate(guild_id)
        playback_lifecycle.set_state(guild_id, "RECOVERING")
        reconcile_listeners(guild)
        functions.music.music.manual_skips.discard(guild_id)
        recovering_guilds.add(guild_id)

        try:
            print(f"[VOICE] Recovering connection for guild {guild_id}")
            if voice_client is not None:
                connection = voice_client._connection
                for task_name in ("_connector", "_runner"):
                    task = getattr(connection, task_name, None)
                    if task is not None and not task.done():
                        task.cancel()
                        await asyncio.gather(task, return_exceptions=True)
                await voice_client.disconnect(force=True)

            new_voice_client = await channel.connect(
                timeout=3,
                reconnect=True
            )

            if not is_current_generation(guild_id, generation):
                await new_voice_client.disconnect(force=True)
                return False

            if current_song is not None and queue is not None:
                await functions.music.music.play_song(
                    new_voice_client,
                    current_song,
                    queue,
                    text_channel,
                    start_offset=resume_offset,
                    suppress_start_effects=True,
                    preserve_session=True,
                    start_paused=was_paused,
                )

            voice_recovery_channels.pop(guild_id, None)
            voice_recovery_offsets.pop(guild_id, None)
            voice_recovery_paused.pop(guild_id, None)

            print(f"[VOICE] Recovery successful for guild {guild_id}")
            return True

        except Exception as e:
            print(f"[VOICE] Recovery failed for guild {guild_id}: {e}")
            return False

        finally:
            recovering_guilds.discard(guild_id)

async def voice_watchdog(client):
    loop = asyncio.get_running_loop()

    print("[VOICE] Watchdog started")

    while not client.is_closed():
        try:
            for guild in client.guilds:
                guild_id = guild.id
                voice_client = guild.voice_client

                if voice_client is None and guild_id not in voice_recovery_channels:
                    voice_disconnect_since.pop(guild_id, None)
                    voice_retry_at.pop(guild_id, None)
                    voice_recovery_attempts.pop(guild_id, None)
                    voice_recovery_offsets.pop(guild_id, None)
                    voice_recovery_paused.pop(guild_id, None)
                    continue

                if voice_client is not None and voice_client.is_connected():
                    if guild_id in voice_disconnect_since:
                        reconcile_listeners(guild)
                    voice_disconnect_since.pop(guild_id, None)
                    voice_retry_at.pop(guild_id, None)
                    voice_recovery_attempts.pop(guild_id, None)
                    voice_recovery_channels.pop(guild_id, None)
                    voice_recovery_offsets.pop(guild_id, None)
                    voice_recovery_paused.pop(guild_id, None)
                    continue

                queue = functions.music.music.music_queues.get(guild_id)

                # No current song means there is nothing to recover.
                if queue is None or queue.current_song is None:
                    voice_recovery_channels.pop(guild_id, None)
                    voice_recovery_offsets.pop(guild_id, None)
                    voice_recovery_paused.pop(guild_id, None)
                    voice_disconnect_since.pop(guild_id, None)
                    voice_retry_at.pop(guild_id, None)
                    voice_recovery_attempts.pop(guild_id, None)
                    continue

                now = loop.time()
                if guild_id not in voice_disconnect_since:
                    voice_disconnect_since[guild_id] = now
                    remember_voice_recovery_state(guild_id)
                    close_listening_intervals(guild_id)
                disconnected_at = voice_disconnect_since[guild_id]

                # Give discord.py time to reconnect on its own.
                if now - disconnected_at < 30:
                    continue

                if now < voice_retry_at.get(guild_id, 0):
                    continue

                print(
                    f"[VOICE] Connection lost for over 30 seconds "
                    f"in guild {guild_id}. Starting recovery."
                )

                success = await recover_voice_connection(guild)

                if success:
                    voice_disconnect_since.pop(guild_id, None)
                    voice_retry_at.pop(guild_id, None)
                    voice_recovery_attempts.pop(guild_id, None)
                else:
                    attempts = voice_recovery_attempts.get(guild_id, 0) + 1
                    voice_recovery_attempts[guild_id] = attempts

                    delays = [5, 10, 20, 30]
                    delay = delays[min(attempts - 1, len(delays) - 1)]

                    voice_retry_at[guild_id] = loop.time() + delay

                    print(
                        f"[VOICE] Recovery attempt {attempts} failed. "
                        f"Retrying in {delay} seconds."
                    )

        except Exception as e:
            print(f"[VOICE] Watchdog error: {e}")

        await asyncio.sleep(5)


def start_voice_watchdog(client):
    global voice_watchdog_task

    if voice_watchdog_task is None or voice_watchdog_task.done():
        voice_watchdog_task = asyncio.create_task(
            voice_watchdog(client)
        )