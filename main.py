
import discord
import os
import atexit
import aiohttp

from private_store.sync import sync_on_startup
from login import log_in
from functions.database.runtime import (
    initialize_database,
    close_database,
)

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

    # Slash commands must be synchronized on every normal startup as well.
    # Keep this outside the reboot-notification branch: otherwise a regular
    # restart returns before syncing newly added or changed command options.

    if os.environ.pop("REBOOT_NOTICE", None) != "1":
        return

    channel_id = os.environ.pop("REBOOT_CHANNEL_ID", None)
    interaction_token = os.environ.pop(
        "REBOOT_INTERACTION_TOKEN", None
    )
    application_id = os.environ.pop(
        "REBOOT_APPLICATION_ID", None
    )

    if channel_id is None:
        return

    # Prefer the original interaction so the notification remains ephemeral.
    if interaction_token and application_id:
        try:
            async with aiohttp.ClientSession() as session:
                url = (
                    f"https://discord.com/api/v10/webhooks/"
                    f"{application_id}/{interaction_token}?wait=true"
                )

                async with session.post(
                    url,
                    json={
                        "content": "Back to work!",
                        "flags": 64, # =ephemeral
                    },
                ) as response:
                    if response.status not in (200, 201):
                        raise RuntimeError(
                            f"Discord API returned {response.status}: "
                            f"{await response.text()}"
                        )

            return

        except Exception as e:
            print(
                f"Ephemeral reboot notification failed: {e}. "
                "Falling back to a public message."
            )

    # Prefix reboot or expired/unusable interaction token.
    try:
        channel = client.get_channel(int(channel_id))

        if channel is None:
            channel = await client.fetch_channel(int(channel_id))

        await channel.send("Back to work!")

    except Exception as e:
        print(f"Failed to send reboot notification: {e}")

    if not slash_commands_synced:
        try:
            synced = await slash_tree.sync()
            slash_commands_synced = True
            print(f"Globally synced {len(synced)} Slash commands.")
        except Exception as e:
            print(f"Failed to sync global Slash commands: {e}")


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
