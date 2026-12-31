"""Interactive, user-facing tutorials for Missu features."""

import discord


TUTORIALS = {
    "music": {
        "title": "Music",
        "steps": [
            (
                "Connect to voice",
                "Join a voice channel first. Missu will connect when you request playback. "
                "You need to be in a voice channel on the same server.",
            ),
            (
                "Play a song",
                "Use `uwu play never gonna give you up` or `/play` and enter a song name, "
                "YouTube URL, or another supported link. Slash autocomplete also offers "
                "`random`, `recommendations`, `favlist`, and `everything`.",
            ),
            (
                "Control playback",
                "Use `skip`, `pause`, `resume`, `restart`, and `stop`. "
                "You can also use the top-level Slash commands `/skip`, `/pause`, "
                "`/resume`, and `/stop`.",
            ),
            (
                "Manage the queue",
                "Use `queue` to inspect upcoming songs, `push` to move a song to the "
                "front, `shuffle` to mix the queue, and `pin`/`unpin` to keep songs "
                "in a preferred order.",
            ),
            (
                "Build your music collection",
                "Save tracks to your favlist or organise them into playlists. "
                "You can add the currently playing track with `np`. "
                "Use the buttons below to explore the dedicated tutorials.",
            ),
        ],
    },
    "playlists": {
        "title": "Playlists",
        "steps": [
            (
                "Create a playlist",
                "Use `uwu playlist create [name]` to create a personal playlist. "
                "Choose a short name that is easy to remember.",
            ),
            (
                "Add and remove songs",
                "Use `uwu playlist add [name] [song or URL]` to add music. "
                "Use `uwu playlist add [name] np` to add the currently playing track. "
                "Remove a song with `uwu playlist remove [name] [index]`.",
            ),
            (
                "View your playlists",
                "Use `uwu playlist showall` to list your playlists and "
                "`uwu playlist show [name]` to inspect one playlist.",
            ),
            (
                "Play a playlist",
                "Use `uwu playlist play [name]` to add its songs to the queue. "
                "You can also use the `/playlist` command and select the Play action. "
                "Other actions include push and pin.",
            ),
            (
                "Share and copy",
                "Playlist visibility is private by default. Use "
                "`uwu playlist visibility on` to allow others to browse your collections. "
                "You can browse or copy another user's visible playlists.",
            ),
        ],
    },
    "favlist": {
        "title": "Favourite songs",
        "steps": [
            (
                "What is your favlist?",
                "Your favlist is a personal collection of favourite tracks. "
                "Use `uwu favlist` or `/music favlist` to view and manage it.",
            ),
            (
                "Add the current song",
                "Use `uwu favlist add np` to save the currently playing track. "
                "In Slash, choose `/music favlist`, action Add song, then select "
                "`np` from the query suggestions.",
            ),
            (
                "Add or remove a song",
                "Use `uwu favlist add [song or URL]` to save another track and "
                "`uwu favlist remove [index]` to remove one.",
            ),
            (
                "Play your favlist",
                "Use `uwu playfav` to add your saved songs to the queue. "
                "You can also choose the favlist source in `/play` autocomplete.",
            ),
            (
                "Browse other users' favlists",
                "You can browse another user's favlist only if they enabled playlist "
                "visibility. Use `uwu playlist visibility on` to let others view yours.",
            ),
        ],
    },
    "recommendations": {
        "title": "Recommendations",
        "steps": [
            (
                "Get personal recommendations",
                "Use `uwu play recommendations` or choose recommendations in "
                "`/play` autocomplete. Missu uses your saved music and rating history "
                "to discover tracks.",
            ),
            (
                "Use selected playlists",
                "You can provide playlist names as recommendation seeds with "
                "`uwu play recommendations [playlist names]`. Your favlist can also "
                "be used as a seed.",
            ),
            (
                "Rate what you hear",
                "Use `uwu like` when you enjoy a track and `uwu dislike` when you "
                "do not. You can also use the corresponding commands under `/music`.",
            ),
            (
                "Skipping affects recommendations",
                "Skipping a track changes its rating too. Saved songs receive a smaller "
                "penalty than songs that are not in your collection. Ratings accumulate "
                "and influence future recommendations.",
            ),
        ],
    },
    "ai": {
        "title": "AI features",
        "steps": [
            (
                "Chat with Missu",
                "Use `uwu ai [prompt]` or `/ai chat` for general questions, "
                "programming help, explanations, calculations, and brainstorming.",
            ),
            (
                "Ask about Missu",
                "Use `uwu ai help [question]` or `/ai help` to ask the specialised "
                "Missu assistant about commands and features. It can consult the project "
                "documentation and relevant source files.",
            ),
            (
                "Research mode",
                "Use `uwu deepseek [question]` or `/deepseek` for web research "
                "and source-backed answers. Research may take longer and availability "
                "depends on the configured search providers.",
            ),
            (
                "Manage your dialogue",
                "Normal AI conversations have persistent history. Use `uwu ai view`, "
                "`uwu ai clear`, `uwu ai browse`, and `uwu ai switch [name]` "
                "to manage your conversations.",
            ),
        ],
    },
    "pos": {
        "title": "Path of Steel",
        "steps": [
            (
                "Start your adventure",
                "Use `uwu pos` or `/pos` and choose Start or continue game. "
                "Missu will load your existing character or guide you through creating one.",
            ),
            (
                "Explore the town",
                "The town is your hub for hunting monsters, managing equipment, crafting, "
                "visiting the merchant, restoring HP and MP, and handling quests.",
            ),
            (
                "Play with Discord controls",
                "Path of Steel uses interactive buttons and menus. Follow the options "
                "shown by the game to navigate its menus and activities.",
            ),
            (
                "Your progress is saved",
                "Character progress is stored persistently, so you can return to your "
                "adventure later. The game is single-player and runs entirely inside Discord.",
            ),
        ],
    },
}


class TutorialView(discord.ui.View):
    def __init__(self, section: str, owner_id: int):
        super().__init__(timeout=300)
        self.section = section
        self.owner_id = owner_id
        self.page = 0
        self._build_buttons()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "These tutorial controls belong to the person who started the tutorial.",
                ephemeral=True,
            )
            return False
        return True

    def _build_buttons(self) -> None:
        self.clear_items()
        previous = discord.ui.Button(
            label="Previous",
            style=discord.ButtonStyle.secondary,
            disabled=self.page == 0,
            row=0,
        )
        previous.callback = self.previous_page
        self.add_item(previous)

        next_button = discord.ui.Button(
            label="Next",
            style=discord.ButtonStyle.primary,
            disabled=self.page >= len(TUTORIALS[self.section]["steps"]) - 1,
            row=0,
        )
        next_button.callback = self.next_page
        self.add_item(next_button)

        if self.section == "music" and self.page == len(TUTORIALS["music"]["steps"]) - 1:
            for target, label in (
                ("playlists", "Playlists tutorial"),
                ("favlist", "Favlist tutorial"),
                ("recommendations", "Recommendations tutorial"),
            ):
                button = discord.ui.Button(
                    label=label,
                    style=discord.ButtonStyle.success,
                    row=1,
                )
                button.callback = self.open_section(target)
                self.add_item(button)

        finish = discord.ui.Button(
            label="Finish",
            style=discord.ButtonStyle.secondary,
            row=0,
        )
        finish.callback = self.finish
        self.add_item(finish)

    def make_embed(self) -> discord.Embed:
        tutorial = TUTORIALS[self.section]
        title, description = tutorial["steps"][self.page]
        embed = discord.Embed(
            title=f"Missu Tutorial · {tutorial['title']}",
            description=f"## {title}\n{description}",
            color=discord.Color.blurple(),
        )
        embed.set_footer(
            text=f"Step {self.page + 1} of {len(tutorial['steps'])} · "
                 f"Section: {self.section}"
        )
        return embed

    async def _refresh(self, interaction: discord.Interaction) -> None:
        self._build_buttons()
        await interaction.response.edit_message(
            embed=self.make_embed(),
            view=self,
        )

    async def previous_page(self, interaction: discord.Interaction) -> None:
        self.page = max(0, self.page - 1)
        await self._refresh(interaction)

    async def next_page(self, interaction: discord.Interaction) -> None:
        self.page = min(
            len(TUTORIALS[self.section]["steps"]) - 1,
            self.page + 1,
        )
        await self._refresh(interaction)

    def open_section(self, section: str):
        async def callback(interaction: discord.Interaction) -> None:
            self.section = section
            self.page = 0
            await self._refresh(interaction)
        return callback

    async def finish(self, interaction: discord.Interaction) -> None:
        self.stop()
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(
            content="Tutorial completed. Have fun exploring Missu!",
            embed=None,
            view=self,
        )

    async def on_timeout(self) -> None:
        for item in self.children:
            item.disabled = True
        if getattr(self, "message", None) is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass


async def tutorial(client, message, content: str = ""):
    section = content.strip().casefold()
    if section not in TUTORIALS:
        available = ", ".join(f"`{name}`" for name in TUTORIALS)
        await message.channel.send(
            "❌ Please specify a valid tutorial section.\n"
            f"Available sections: {available}.\n"
            "Example: `uwu tutorial music` or `/tutorial section: music`."
        )
        return

    view = TutorialView(section, message.author.id)
    sent_message = await message.channel.send(
        embed=view.make_embed(),
        view=view,
    )
    view.message = sent_message
