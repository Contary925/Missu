from classes.guild import Guild
from classes.user import User
from functions.music.music import middlewareQueueAction

async def toggle_voice_silent(client, message, content):
    if not message.guild:
        return await message.channel.send("Command only available in servers!")
    guild = Guild(message.guild.id)
    user = User(message.author.id)
    if user.perms != "administrator":
        return await message.channel.send("Only administrators can change server settings.")
    match guild.get_voice_silent():
        case False:
            guild.set_voice_silent(True)
            return await message.channel.send("Guild music playback settings changed to Silent mode. Run the command again to toggle back.")
        case True:
            guild.set_voice_silent(False)
            return await message.channel.send("Guild music playback changed to Normal mode.")

async def change_voice_volume(client, message, content):
    if not message.guild:
        return await message.channel.send("Command only available in servers!")
    guild = Guild(message.guild.id)
    user = User(message.author.id)
    if user.perms != "administrator":
        return await message.channel.send("Only administrators can change server settings.")
    try:
        volume = float(content.strip())
    except Exception:
        return await message.channel.send("Example: uwu volume 0.5")
    if volume < 0 or volume > 2:
        return await message.channel.send("Allowed value range: 0.0 (silence) - 2.0 (200%)")
    guild.set_voice_volume(volume)
    await message.channel.send(f"Volume changed to {int(volume*100)}%!")
    _, voice_client, ok = await middlewareQueueAction(message, force_connection=False)
    if ok and voice_client.source:
        print("Changing volume")
        voice_client.source.volume = volume
    return
    