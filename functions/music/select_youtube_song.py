import asyncio
import discord
from functions.music.get_youtube_info import search_youtube_multiple, get_youtube_info

NUMBER_EMOJIS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]


def format_duration(seconds):
    if seconds is None:
        return "Unknown duration"
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02}:{seconds:02}"
    return f"{minutes}:{seconds:02}"


class SongSelectionView(discord.ui.View):
    def __init__(self, candidates, owner_id):
        super().__init__(timeout=60)
        self.candidates = candidates
        self.owner_id = owner_id
        self.selected_index = None
        self.message = None

        for index, song in enumerate(candidates):
            button = discord.ui.Button(
                label=str(index + 1),
                emoji=NUMBER_EMOJIS[index],
                style=discord.ButtonStyle.primary,
            )
            button.callback = self.make_callback(index)
            self.add_item(button)

    def make_callback(self, index):
        async def callback(interaction):
            self.selected_index = index
            await interaction.response.edit_message(
                content=f"Selected **{self.candidates[index]['title']}**.",
                view=None,
            )
            self.stop()
        return callback

    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "Only the command author can select a song.",
                ephemeral=True,
            )
            return False
        return True

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(
                    content="Song selection timed out.",
                    view=self,
                )
            except discord.HTTPException:
                pass


async def select_youtube_song(client, message, query, select_limit=5):
    process_message = await message.channel.send("Searching for songs...")
    if select_limit > 10:
        select_limit = 10
    candidates = await search_youtube_multiple(query, limit=select_limit)
    if not candidates:
        await process_message.edit(content="No results found. Try another search.")
        return process_message, []

    lines = []
    for i, song in enumerate(candidates):
        title = song["title"]
        uploader = song.get("uploader") or "Unknown artist"
        duration = format_duration(song.get("duration"))
        lines.append(
            f"**{i + 1}. [{title}](<{song['webpage_url']}>)**Channel: {uploader} ({duration})"
        )

    selection = SongSelectionView(candidates, message.author.id)
    results_message = await process_message.edit(
        content=(
            "**Select a song using the buttons below:**\\n\\n"
            + "\\n".join(lines)
        ),
        view=selection,
    )
    selection.message = results_message
    timed_out = await selection.wait()
    if timed_out or selection.selected_index is None:
        return process_message, []

    selected = candidates[selection.selected_index]
    songs = await get_youtube_info(selected["webpage_url"])
    if not songs:
        await results_message.edit(
            content="Failed to load the selected song.",
            view=None,
        )
        return results_message, []
    return results_message, songs
