
import os
import shutil

from functions.shutdown import shutdown
from classes.user import User


async def reboot(client, message):
    user = User(message.author.id, None)

    if user.perms != "administrator":
        return await message.channel.send(
            "This command can only be executed by an admin."
        )

    # Check the restart executable before shutting down.
    uv = shutil.which("uv")

    if uv is None:
        return await message.channel.send(
            "Reboot failed: uv executable not found."
        )

    # Shutdown must complete successfully before restarting.
    shutdown_ok = await shutdown(
        client,
        message,
        admin_allow=True,
    )

    if not shutdown_ok:
        return

    os.environ["REBOOT_NOTICE"] = "1"
    os.environ["REBOOT_CHANNEL_ID"] = str(message.channel.id)

    os.execv(uv, [uv, "run", "main.py"])
