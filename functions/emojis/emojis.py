from classes.user import User
from classes.guild import Guild
import re
import discord

async def emoji(client, message, content):
    content = content.strip()
    CMDS = {
        "add all": add_all,
        "create all": add_all,
        "remove all": remove_all,
        "delete all": remove_all,
        "show all": show_all,
        "add": add,
        "create": add,
        "remove": remove,
        "delete": remove,
        "show": show,
    }
    for cmd in CMDS:
        if (content.casefold() == cmd) or content.casefold().startswith(cmd + " "):
            args = content[len(cmd):].strip()
            handler = CMDS[cmd]
            return await handler(client, message, args)
    return await message.channel.send("Invalid syntax! Usage: uwu sticker add/remove [sticker or its name in ::] [sticker ID if adding by name and ID]")

async def add_all(client, message, args):
    await add(client, message, args, server_wide=True)

async def remove_all(client, message, args):
    await remove(client, message, args, server_wide=True)

async def show_all(client, message, args):
    await show(client, message, args, server_wide=True) 

async def add(client, message, args, server_wide=False):
    args = args.strip()
    match = re.fullmatch(
        r"(?:<(a?):([a-zA-Z0-9_]+):(\d+)>|"
        r"(a?):([a-zA-Z0-9_]+):\s+(\d+))",
        args.strip()
    )
    if not match:
        return await message.channel.send("❌ Invalid emoji syntax!")
    if match.group(1) is not None:
        animated, name, emoji_id = match.group(1, 2, 3)
    else:
        animated, name, emoji_id = match.group(4, 5, 6)
    animated = bool(animated)
    key = f":{name}:"
    value = f"<{'a' if animated else ''}:{name}:{emoji_id}>"
    print(repr(value))
    if not await check_emoji(message, name, value):
        return
    user = User(message.author.id)
    additional=""
    match server_wide:
        case True:
            additional=" for all server messages."
            if not message.guild:
                return await message.channel.send("Command only available in servers.")
            if not message.channel.permissions_for(message.author).manage_messages:
                return await message.channel.send("You need Manage Messages permission to use this command.")
            guild = Guild(message.guild.id)
            guild.save_emoji(key, value)
        case False:
            user.save_emoji(key, value)
    return await message.channel.send(f"Done! Saved emoji {value} as {key}{additional}.")
    
    
async def remove(client, message, args, server_wide=False):
    key = args.strip()
    if not re.fullmatch(r":[a-zA-Z0-9_]+:", key):
        return await message.channel.send(
            "❌ Invalid emoji alias!"
        )
    user = User(message.author.id)
    additional = ""
    match server_wide:
        case True:
            additional=" for all server messages."
            if not message.guild:
                return await message.channel.send("Command only available in servers.")
            if not message.channel.permissions_for(message.author).manage_messages:
                return await message.channel.send("You need Manage Messages permission to use this command.")
            guild = Guild(message.guild.id)
            if not guild.remove_saved_emoji(key):
                return await message.channel.send("Failed to remove the specified emoji from server data. Are you sure it was added?")
        case False:
            if not user.remove_saved_emoji(key):
                return await message.channel.send("Failed to remove the specified emoji from server data. Are you sure it was added?")
    return await message.channel.send(f"Done! Removed emoji {key}{additional}")

async def show(client, message, args, server_wide=False):
    if server_wide:
        if not message.guild:
            return await message.channel.send("Command only available in servers.")
        guild = Guild(message.guild.id)
        emojis = guild.get_emojis()
        title = "Server emojis"
    else:
        user = User(message.author.id)
        emojis = user.emojis
        title = "Your emojis"
        print(repr(user.emojis))
    if not emojis:
        return await message.channel.send(
            f"{title} list is empty!"
        )
    result = f"**{title}:**\n"
    for key, value in emojis.items():
        result += f"{key} → {value}\n"
    return await message.channel.send(result)

async def check_emoji(message, name, emoji):
    class EmojiConfirmation(discord.ui.View):
        def __init__(self):
            super().__init__(timeout=60)
            self.result = False
        async def interaction_check(self, interaction):
            if interaction.user.id != message.author.id:
                await interaction.response.send_message(
                    "This confirmation isn't for you.",
                    ephemeral=True
                )
                return False
            return True
        @discord.ui.button(
            label="Confirm",
            emoji="✅",
            style=discord.ButtonStyle.success
        )
        async def confirm(self, interaction, button):
            self.result = True
            self.stop()
            await interaction.response.edit_message(
                content=f"✅ Emoji `:{name}:` confirmed: {emoji}",
                view=None
            )
        @discord.ui.button(
            label="Cancel",
            emoji="❌",
            style=discord.ButtonStyle.danger
        )
        async def cancel(self, interaction, button):
            self.stop()
            await interaction.response.edit_message(
                content="❌ Emoji addition cancelled.",
                view=None
            )
    view = EmojiConfirmation()
    await message.channel.send(
        content=(
            f"**Name:** `:{name}:`\n"
            f"**Emoji:** {emoji}\n"
            "**Do you want to add it?**"
        ),
        view=view
    )
    await view.wait()
    return view.result