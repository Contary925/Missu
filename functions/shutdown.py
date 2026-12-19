
from functions.check_owner import check_owner
from classes.user import User


async def shutdown(client, message, admin_allow=False):
    is_owner = await check_owner(message)
    is_admin = User(message.author.id).perms == "administrator"

    if not (is_owner or (admin_allow and is_admin)):
        await message.channel.send(
            "Command restricted to be executed by the bot owner only."
        )
        return False

    try:
        await message.channel.send(
            "Saving private data and shutting down..."
        )
    except Exception as e:
        print(f"Shutdown notification failed: {e}")

    try:
        # managed_close handles the final save,
        # Discord shutdown and lock release.
        await client.close()

    except Exception as e:
        print(f"Shutdown failed: {e}")

        try:
            await message.channel.send(
                "Shutdown failed. The bot may still be running "
                "and holding the private vault lock."
            )
        except Exception:
            pass

        return False

    return True
