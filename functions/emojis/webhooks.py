import re
import discord
from classes.user import User
from classes.guild import Guild

async def check_for_emojis(message):
    if message.author.bot or not message.guild:
        return
    user_emojis = User(message.author.id).emojis
    guild_emojis = Guild(message.guild.id).get_emojis()
    # User aliases have priority over server aliases
    emojis = {**guild_emojis, **user_emojis}
    pattern = re.compile(r":[a-zA-Z0-9_]+:")
    content = message.content
    replaced = False
    def replace(match):
        nonlocal replaced
        emoji = emojis.get(match.group(0))
        if emoji is None:
            return match.group(0)
        replaced = True
        return emoji
    content = pattern.sub(replace, content)
    if not replaced:
        return
    webhook = next(
        (
            hook for hook in await message.channel.webhooks()
            if hook.name == "Missu"
        ),
        None
    )
    if webhook is None:
        webhook = await message.channel.create_webhook(name="Missu")
    await webhook.send(
        content=content,
        username=message.author.display_name,
        avatar_url=message.author.display_avatar.url,
        wait=True
    )
    await message.delete()