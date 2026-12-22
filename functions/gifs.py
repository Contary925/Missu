import functions.call_function
from classes.gif import Gif
from classes.user import User


async def gif(client, message, content):
    called = await functions.call_function.call_function(client, message, 'gif_'+content)
    if not called :
        await message.channel.send("Available functions: gif add, gif remove")

async def gif_add(client, message, content):
    user = User(message.author.id, None)
    if not user.perms == "administrator" :
        return await message.channel.send("This command can only be executed by an admin.")
    args = content.split(' ', maxsplit=1)
    if not len(args) == 2 :
        return await message.channel.send("Invalid arguments! Usage: gif add gif_type your_gif_url_here")
    [type, url] = args
    if not type in ["hug", "pat", "kiss", "bite", "lick", "bonk"] :
        return await message.channel.send("Wrong gif type!")
    gif = Gif(client, message, type, url)
    await gif.check()

async def gif_list(client, message, content):
    gif_type = content.strip().lower()
    if gif_type not in ["hug", "pat", "kiss", "bite", "lick", "bonk"]:
        return await message.channel.send("Wrong gif type!")
    gif = Gif(client, message, gif_type, None)
    await gif.list()

async def gif_remove(client, message, content):
    user = User(message.author.id, None)
    if not user.perms == "administrator":
        return await message.channel.send("This command can only be executed by an admin.")
    args = content.split(' ', maxsplit=1)
    if not len(args) == 2 :
        return await message.channel.send("Invalid arguments! Usage: gif remove gif_type gif_index (check index from the list)")
    [type, index] = args
    if not index.isdigit() :
        return await message.channel.send("Invalid index!")
    index = int(index)
    gif = Gif(client, message, type, None)
    await gif.remove(index)