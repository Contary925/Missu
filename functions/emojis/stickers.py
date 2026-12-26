

async def sticker(client, message, content):
    CMDS = {
        "add": add,
        "create": add,
        "remove": remove,
        "delete": remove,
    }
    for cmd in CMDS:
        if content.casefold().startswith(cmd + " "):
            args = content[len(cmd):].strip()
            handler = CMDS[cmd]
            return await handler(client, message, args)
    return await message.channel.send("Invalid syntax! Usage: uwu sticker add/remove [sticker or its name in ::] [sticker ID if adding by name and ID]")

async def add(client, message args):
    pass

async def remove(client, message, args):
    pass