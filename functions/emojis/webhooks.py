import re
import discord
from classes.user import User
from classes.guild import Guild
webhook_cache = {}

async def check_for_emojis(message):
    if message.author.bot or not message.guild:
        return
    permissions = message.channel.permissions_for(message.guild.me)
    if not permissions.manage_messages:
        return
    if not permissions.manage_webhooks:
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
    reply_prefix, allowed_mentions = await get_reply_prefix(message)
    content = reply_prefix + content
    webhook = await get_webhook(message.channel)
    files = [
        await attachment.to_file()
        for attachment in message.attachments
    ]
    try:
        chunks = split_message(content)
        for index, chunk in enumerate(chunks):
            await webhook.send(
                content=chunk,
                username=message.author.display_name,
                avatar_url=message.author.display_avatar.url,
                files=files if index == 0 else [],
                embeds=message.embeds if index == 0 else [],
                allowed_mentions=allowed_mentions,
                wait=True
            )
    except Exception as e:
        print(f"Error sending webhook: {e}")
        return
    finally:
        for file in files:
            file.close()
    await message.delete()

async def get_webhook(channel):
    webhook = webhook_cache.get(channel.id)
    if webhook is not None:
        return webhook
    webhooks = await channel.webhooks()
    webhook = next(
        (hook for hook in webhooks if hook.name == "Missu"),
        None
    )
    if webhook is None:
        webhook = await channel.create_webhook(name="Missu")
    webhook_cache[channel.id] = webhook
    return webhook

def split_message(content, limit=2000):
    chunks = []
    while len(content) > limit:
        split_at = content.rfind("\n", 0, limit)
        if split_at == -1:
            split_at = content.rfind(" ", 0, limit)

        if split_at == -1 or split_at < limit // 2:
            split_at = limit
        chunks.append(content[:split_at])
        content = content[split_at:].lstrip()
    if content:
        chunks.append(content)
    return chunks

async def get_reply_prefix(message):
    reference = message.reference
    if not reference or not reference.message_id:
        return "", discord.AllowedMentions.none()
    replied_message = reference.resolved
    if not isinstance(replied_message, discord.Message):
        try:
            replied_message = await message.channel.fetch_message(
                reference.message_id
            )
        except discord.HTTPException:
            return "", discord.AllowedMentions.none()
    jump_url = replied_message.jump_url
    should_ping = any(
        user.id == replied_message.author.id
        for user in message.mentions
    )
    if should_ping:
        return (
            f"{replied_message.author.mention} {jump_url}\n",
            discord.AllowedMentions(
                users=[replied_message.author]
            )
        )
    return (
        f"{jump_url}\n",
        discord.AllowedMentions.none()
    )