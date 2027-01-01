
import asyncio

from functions.check_owner import check_owner
from classes.user import User

from private_store.runtime import (
    get_store,
    get_autosaver,
    get_sync_lock,
)
from private_store.sync import sync_on_shutdown
from functions.database.runtime import database_sync_guard


def _sync_database_and_git() -> bool:
    # The guard blocks repository reads/writes until Git has staged and pushed
    # the checkpointed main database file.
    with database_sync_guard():
        return sync_on_shutdown()


async def sync_to_github(message, admin_allow=False):
    is_owner = await check_owner(message)
    is_admin = User(message.author.id).perms == "administrator"

    if not (is_owner or (admin_allow and is_admin)):
        return False

    try:
        await message.channel.send(
            "Saving private data and uploading to GitHub..."
        )

        store = get_store()
        autosaver = get_autosaver()

        async with get_sync_lock():
            try:
                # Stop periodic writes and perform a final save.
                await autosaver.stop()

                # Checkpoint SQLCipher and keep its repository locked until
                # the database snapshot has been pushed to the remote.
                sync_ok = await asyncio.to_thread(
                    _sync_database_and_git
                )

            finally:
                # Resume periodic saving while the bot keeps running.
                autosaver.start()

        if not sync_ok:
            await message.channel.send(
                "GitHub synchronization failed. "
                "Local encrypted data is preserved."
            )
            return False

        await message.channel.send(
            "Uploaded successfully!"
        )
        return True

    except Exception as e:
        print(f"Git synchronization failed: {e}")

        try:
            await message.channel.send(
                "Git synchronization failed. "
                "Local data has not been discarded."
            )
        except Exception:
            pass

        return False
