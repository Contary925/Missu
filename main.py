
import discord
import os
import atexit

from private_store.sync import sync_on_startup
from login import log_in
from functions.database.runtime import (
    initialize_database,
    close_database,
    get_database_repository,
)
from functions.database.legacy_migration import migrate_legacy_song_ratings

from private_store.runtime import (
    prepare_private_store,
    attach_private_store,
    start_autosave,
)

from shared.ID import *

[client, api_key, identity_path] = log_in()

# Acquire the single-process lock before recovering open SQLCipher sessions.
# Otherwise a second process could mark the first process's live sessions
# as orphaned before it fails to acquire the PrivateStore lock.
store = prepare_private_store(
    identity_path,
    preflight=sync_on_startup,
)

initialize_database()
from functions.music.session_tracker import (
    close_all_playback_sessions,
    reconcile_listeners,
)


def shutdown_runtime():
    close_all_playback_sessions("stopped")
    close_database()


atexit.register(shutdown_runtime)

from functions.on_msg import on_msg
from functions.music.watchdog import start_voice_watchdog, remember_voice_channel
from functions.commands.slash import build_command_tree

attach_private_store(client, store, interval=60)

# Import legacy ratings before commands become available. The importer is
# transactional and idempotent; the vault field is intentionally retained.
migrate_legacy_song_ratings(store, get_database_repository())

slash_tree = build_command_tree(client)
slash_commands_synced = False


@client.event
async def on_ready():
    global slash_commands_synced

    start_autosave()

    await client.change_presence(
        activity=discord.Game(name="uwu help")
    )

    start_voice_watchdog(client)

    print(f"Logged in as {client.user}")

    if not slash_commands_synced:
        try:
            synced = await slash_tree.sync()
            slash_commands_synced = True
            print(f"Globally synced {len(synced)} Slash commands.")
        except Exception as e:
            print(f"Failed to sync global Slash commands: {e}")

    if os.environ.pop("REBOOT_NOTICE", None) != "1":
        return

    channel_id = os.environ.pop("REBOOT_CHANNEL_ID", None)

    if channel_id is None:
        return

    try:
        channel = client.get_channel(int(channel_id))

        if channel is None:
            channel = await client.fetch_channel(int(channel_id))

        await channel.send("Back to work!")

    except Exception as e:
        print(f"Failed to send reboot notification: {e}")


@client.event
async def on_voice_state_update(member, before, after):
    if client.user is not None and member.id == client.user.id:
        if after.channel is None and before.channel is not None:
            remember_voice_channel(member.guild, before.channel)
        reconcile_listeners(
            member.guild,
            voice_channel=after.channel,
            explicit_channel=True,
        )
    else:
        reconcile_listeners(member.guild)


@client.event
async def on_message(message):
    await on_msg(client, message)


client.run(api_key)
