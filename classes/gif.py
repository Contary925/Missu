import json
import discord
import asyncio
import random
from functions.check_confirmation import check_confirmation
import threading
GIF_LOCK = threading.Lock()

class Gif:
    def __init__(self, client, message, type, url):
        self.url = url
        self.type = type
        self.gifs = self.read_gifs()
        self.message = message
        self.client = client

    def read_gifs(self):
        with GIF_LOCK:
            with open('shared/gifs.json', 'r+') as f:
                gifs = json.load(f)
        return gifs

    async def send(self, title):
        embed = discord.Embed(
            title=title,
            color =0xE8D1EA,
            )
        embed.set_image(
            url = self.url
        )
        return await self.message.channel.send(embed = embed)

    async def check(self):
        bot_message = await self.send("Is this a valid gif? Confirm by pressing ✅, or decline by pressing ❌.")
        check_result = await check_confirmation(self.message, self.client, bot_message)
        if check_result == 1:
            result = self.add()
            return await self.message.channel.send(result)
        return await self.message.channel.send("Action declined by user.")

    def add(self):
        with GIF_LOCK:
            with open('shared/gifs.json', 'r+') as f:
                self.gifs = json.load(f)
            if not self.type in self.gifs:
                self.gifs[self.type] = [] #finally, a list instead of a dict
            if self.url in self.gifs[self.type]:
                return "The gif is already in the list!"
            self.gifs[self.type].append(self.url)
            with open('shared/gifs.json', 'w') as f:
                json.dump(self.gifs, f)
        return "Added successfully!"

    def select_random(self):
        if not self.type in self.gifs:
            return None
        gifs_list = self.gifs[self.type]
        if gifs_list == []:
            return None
        selected_gif_url = random.choice(gifs_list)
        return selected_gif_url

    async def list(self):
        if not self.type in self.gifs or not self.gifs[self.type]:
            return await self.message.channel.send("No gifs of this type yet!")
        gifs_list = self.gifs[self.type]
        content = f"Gifs of the {self.type} type:\\n"
        for i in range(0, min(len(gifs_list), 20)):
            content += f"{i+1}. {gifs_list[i]}\\n"
            if i == 19:
                content += "Cannot list even more..."
        if len(gifs_list) == 1:
            return await self.message.channel.send(
                content,
                embed=discord.Embed(title="Gif 1 of 1").set_image(url=gifs_list[0]),
            )
        pagination = GifListView(gifs_list, self.message.author.id, self.type)
        bot_message = await self.message.channel.send(
            content,
            embed=pagination.get_embed(),
            view=pagination,
        )
        pagination.message = bot_message

    async def remove(self, index):
        with GIF_LOCK:
            with open('shared/gifs.json', 'r+') as f:
                self.gifs = json.load(f)
        if not self.type in self.gifs:
            return await self.message.channel.send("There are no gifs of this type!")
        if index < 1 or index > len(self.gifs[self.type]):
            return await self.message.channel.send(f"There is no gif with such index. Double check with gif list {self.type}!")
        self.url = self.gifs[self.type][index-1]
        bot_message = await self.send("Is this the gif you want to remove?")
        check_result = await check_confirmation(self.message, self.client, bot_message)
        if check_result == 1:
            with GIF_LOCK:
                with open('shared/gifs.json', 'r+') as f:
                    self.gifs = json.load(f)
                if self.type not in self.gifs or self.url not in self.gifs[self.type]:
                    return await self.message.channel.send("This gif has already been removed!")
                self.gifs[self.type].remove(self.url)
                with open('shared/gifs.json', 'w') as f:
                    json.dump(self.gifs, f)
            return await self.message.channel.send("Gif successfully removed from the list!")
        return await self.message.channel.send("Action declined by user.")
