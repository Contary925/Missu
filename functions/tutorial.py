"""Interactive, user-facing tutorials for Missu."""

import re

import discord


TUTORIALS = {
    "general": {
        "title": "Getting started",
        "steps": [
            (
                "Welcome to Missu!",
                "Missu brings several features directly into Discord: music playback and "
                "collections, AI tools, and Path of Steel, a self-contained RPG. "
                "Choose a topic below to explore it, or continue for a quick overview.",
            ),
            (
                "Music and collections",
                "Play tracks, manage the queue, save favourites, create playlists, and "
                "discover music through recommendations. The Music tutorial links to "
                "dedicated Playlists, Favlist, and Recommendations tutorials.",
            ),
            (
                "AI features",
                "Use AI Mode for general conversations, AI Help for questions about "
                "Missu itself, and Deep Mode for research-oriented questions.",
            ),
            (
                "Path of Steel",
                "Play a single-player RPG without leaving Discord. Your character and "
                "progress are saved so you can return to your adventure later.",
            ),
            (
                "Choose your next step",
                "Select any tutorial from the menu. You can return to this overview from "
                "every tutorial, switch topics as often as you like, or finish whenever "
                "you have seen enough.",
            ),
        ],
    },
    "music": {
        "title": "Music",
        "steps": [
            {
                "title": "Connect to voice",
                "description": "Join a voice channel first. Missu connects when you request playback. "
                               "You need to be in a voice channel on the same server.",
            },
            {
                "title": "Play a song",
                "description": "Use `uwu play never gonna give you up` or `/play search` to search for a "
                               "song name or YouTube URL. Dedicated Slash commands are available "
                               "for `/play random`, `/play recommendations`, `/play everything` "
                               "and `/playfav`.",
                "exercise": "song",
            },
            {
                "title": "Control playback",
                "description": "Use `skip`, `pause`, `resume`, `restart`, and `stop`. "
                               "You can also use the top-level Slash commands `/skip`, `/pause`, "
                               "`/resume`, and `/stop`.",
            },
            {
                "title": "Manage the queue",
                "description": "Use `queue` to inspect upcoming songs, `push` to move a song "
                               "to the front, `shuffle` to mix the queue, and `pin`/`unpin` "
                               "to keep songs in a preferred order.",
                "exercise": "queue",
            },
            {
                "title": "Build your music collection",
                "description": "Save tracks to your favlist or organise them into playlists. "
                               "You can add the currently playing track with `np`. "
                               "Choose a dedicated tutorial below to learn more.",
            },
        ],
    },
    "playlists": {
        "title": "Playlists",
        "steps": [
            {
                "title": "Create a playlist",
                "description": "Use `uwu playlist create [name]` or `/playlist create`. "
                               "Choose a short name that is easy to remember. Rename a playlist with `uwu playlist rename [old name] as [new name]` or `/playlist rename`.",
                "exercise": "playlist",
            },
            {
                "title": "Merge playlists",
                "description": "Use `uwu playlist merge [name1], [name2] as [new name]` or "
                               "`/playlist merge` to combine two collections into a new playlist. "
                               "Duplicate YouTube videos are included only once. Add `--delete-sources` "
                               "to delete both originals after a successful merge; they are kept by default. You can reuse either source name for the result when deletion is enabled. "
                               "The Slash command has the optional `delete_sources` setting. Playlist names "
                               "cannot contain ` as ` because it is the command separator.",
            },
            {
                "title": "Add and remove songs",
                "description": "Use `uwu playlist add [name] [song or URL]` to add music. "
                               "Use `np` to add the currently playing track. Remove a song "
                               "with `uwu playlist remove [name] [index]`.",
                "exercise": "np",
            },
            {
                "title": "View your playlists",
                "description": "Use `uwu playlist showall` to list your playlists and "
                               "`uwu playlist show [name]` to inspect one playlist. "
                               "In Slash, use `/playlist show-all` or `/playlist show`.",
            },
            {
                "title": "Play a playlist",
                "description": "Use `uwu playlist play [name]` or `/playlist play`. "
                               "Type `default` in the playlist name autocomplete to select "
                               "your default playlist.",
                "exercise": "default",
            },
            {
                "title": "Share and copy",
                "description": "Playlist visibility is private by default. Use "
                               "`uwu playlist visibility on` to allow others to browse "
                               "your collections. You can browse or copy visible playlists.",
            },
        ],
    },
    "favlist": {
        "title": "Favourite songs",
        "steps": [
            {
                "title": "What is your favlist?",
                "description": "Your favlist is a personal collection of favourite tracks. "
                               "Use `uwu favlist` or `/music favlist` to view and manage it.",
            },
            {
                "title": "Add the current song",
                "description": "Use `uwu favlist add np` to save the currently playing track. "
                               "In Slash, choose `/music favlist`, action Add song, then select "
                               "`np` from the query suggestions.",
                "exercise": "np",
            },
            {
                "title": "Add or remove a song",
                "description": "Use `uwu favlist add [song or URL]` to save another track "
                               "and `uwu favlist remove [index]` to remove one.",
                "exercise": "song",
            },
            {
                "title": "Play your favlist",
                "description": "Use `uwu playfav` to add your saved songs to the queue. "
                               "You can also use the dedicated `/playfav` command.",
            },
            {
                "title": "Browse other users' favlists",
                "description": "You can browse another user's favlist only if they enabled "
                               "playlist visibility. Use `uwu playlist visibility on` to "
                               "let others view yours.",
            },
        ],
    },
    "recommendations": {
        "title": "Recommendations",
        "steps": [
            {
                "title": "Get personal recommendations",
                "description": "Use `uwu play recommendations` or `/play recommendations`. "
                               "Missu uses your saved music and rating history to discover tracks.",
                "exercise": "recommendations",
            },
            {
                "title": "Use selected playlists",
                "description": "Provide playlist names as recommendation seeds with "
                               "`uwu play recommendations [playlist names]` or the playlists "
                               "autocomplete in `/play recommendations`. Your favlist can also be used.",
            },
            {
                "title": "Rate what you hear",
                "description": "Use `uwu like` when you enjoy a track and `uwu dislike` "
                               "when you do not. You can also use the corresponding commands "
                               "under `/music`.",
                "exercise": "rating",
            },
            {
                "title": "Skipping affects recommendations",
                "description": "Skipping a track changes its rating too. Saved songs receive "
                               "a smaller penalty than songs that are not in your collection. "
                               "Ratings accumulate and influence future recommendations.",
            },
        ],
    },
    "ai": {
        "title": "AI features",
        "steps": [
            {
                "title": "Chat with Missu",
                "description": "Use `uwu ai [prompt]` or `/ai chat` for general questions, "
                               "programming help, explanations, calculations, and brainstorming.",
                "exercise": "ai",
            },
            {
                "title": "Ask about Missu",
                "description": "Use `uwu ai help [question]` or `/ai help` to ask the "
                               "specialised Missu assistant about commands and features. "
                               "It can consult project documentation and relevant source files.",
            },
            {
                "title": "Research mode",
                "description": "Use `uwu deepseek [question]` or `/deepseek` for web "
                               "research and source-backed answers. Research may take longer "
                               "and availability depends on configured search providers.",
            },
            {
                "title": "Manage your dialogue",
                "description": "Normal AI conversations have persistent history. Use "
                               "`uwu ai view`, `uwu ai clear`, `uwu ai browse`, and "
                               "`uwu ai switch [name]` to manage your conversations.",
            },
        ],
    },
    "pos": {
        "title": "Path of Steel",
        "steps": [
            {
                "title": "Start your adventure",
                "description": "Use `uwu pos` or `/pos` and choose Start or continue game. "
                               "Missu loads your existing character or guides you through "
                               "creating one.",
            },
            {
                "title": "Explore the town",
                "description": "The town is your hub for hunting monsters, managing equipment, "
                               "crafting, visiting the merchant, restoring HP and MP, and "
                               "handling quests.",
            },
            {
                "title": "Play with Discord controls",
                "description": "Path of Steel uses interactive buttons and menus. Follow the "
                               "options shown by the game to navigate its menus and activities.",
                "exercise": "pos",
            },
            {
                "title": "Your progress is saved",
                "description": "Character progress is stored persistently, so you can return "
                               "to your adventure later. The game is single-player and runs "
                               "entirely inside Discord.",
            },
        ],
    },
}


EXERCISES = {
    "song": (
        "Play a song",
        "Full command",
        "Write a complete command to play a song of your choice.",
        "Use either `uwu play <song name or URL>` or `/play search query:<song name or URL>`. Include the command and its query argument.",
    ),
    "queue": (
        "Show the queue",
        "Full command",
        "Write a command that displays the current music queue.",
        "Use `uwu queue` or `/queue`. The queue command takes no arguments.",
    ),
    "playlist": (
        "Create a playlist",
        "Full command",
        "Write a command to create a playlist named **Road Trip**.",
        "Prefix: `uwu playlist create Road Trip`. Slash: `/playlist action:create name:Road Trip`.",
    ),
    "np": (
        "Add the current song",
        "Full command",
        "Write a command to add the currently playing song to the playlist **Road Trip**.",
        "Prefix: `uwu playlist add Road Trip np`. Slash: `/playlist action:add name:Road Trip value:np`. Both the playlist name and `np` are required.",
    ),
    "default": (
        "Set a default playlist",
        "Full command",
        "Write a command to set **Road Trip** as your default playlist.",
        "Prefix: `uwu playlist default set Road Trip`. Slash: `/playlist action:set-default name:Road Trip`.",
    ),
    "recommendations": (
        "Play recommendations",
        "Full command",
        "Write a command to start music recommendations.",
        "Use `uwu play recommendations` or `/play recommendations`. The dedicated command accepts optional playlist seeds.",
    ),
    "rating": (
        "Like the current song",
        "Full command",
        "Write a command to positively rate the currently playing song.",
        "Use `uwu like` or `/music like`. This command rates the current track and takes no song-name argument.",
    ),
    "ai": (
        "Ask Missu AI",
        "Full command",
        "Write a command asking Missu AI: **What is a Python decorator?**",
        "Prefix: `uwu ai What is a Python decorator?`. Slash: `/ai chat action:ask query:What is a Python decorator?`. Include action `ask` and put the prompt in `query`.",
    ),
    "pos": (
        "Open Path of Steel",
        "Full command",
        "Write a command to start or continue Path of Steel.",
        "Use `uwu pos` or `/pos action:play`. The Slash command requires the Start or continue game action (`play`).",
    ),
}


def _normalise_command(value: str) -> str:
    value = value.strip().casefold()
    value = re.sub(r"\s+", " ", value)
    return value.rstrip()


def validate_exercise(kind: str, value: str) -> bool:
    value = _normalise_command(value)

    if kind == "song":
        return bool(
            re.fullmatch(r"uwu play .{2,}", value)
            or re.fullmatch(r"/play search query:.{2,}", value)
        )
    if kind == "queue":
        return value in {"uwu queue", "/queue"}
    if kind == "playlist":
        return bool(
            re.fullmatch(r"uwu playlist create .{2,}", value)
            or re.fullmatch(r"/playlist action:create name:.{2,}", value)
        )
    if kind == "np":
        return bool(
            re.fullmatch(r"uwu playlist add .+ np", value)
            or re.fullmatch(r"/playlist action:add name:.+ value:np", value)
        )
    if kind == "default":
        return bool(
            re.fullmatch(r"uwu playlist default set .{2,}", value)
            or re.fullmatch(r"/playlist action:set-default name:.{2,}", value)
        )
    if kind == "recommendations":
        return value in {
            "uwu play recommendations",
            "/play recommendations",
        }
    if kind == "rating":
        return value in {"uwu like", "/music like"}
    if kind == "ai":
        return bool(
            re.fullmatch(r"uwu ai .{2,}", value)
            or re.fullmatch(r"/ai chat action:ask query:.{2,}", value)
        )
    if kind == "pos":
        return value in {"uwu pos", "/pos action:play"}
    return False


class ExerciseModal(discord.ui.Modal):
    def __init__(self, view: "TutorialView", kind: str):
        title, placeholder, _, _ = EXERCISES[kind]
        super().__init__(title=title[:45], timeout=180)
        self.tutorial_view = view
        self.kind = kind
        self.answer = discord.ui.TextInput(
            label=placeholder[:45],
            placeholder="Type your answer here...",
            max_length=200,
        )
        self.add_item(self.answer)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if validate_exercise(self.kind, self.answer.value):
            self.tutorial_view.exercise_passed = True
            self.tutorial_view.page += 1
            self.tutorial_view._build_buttons()
            await interaction.response.edit_message(
                content="✅ Correct! Let's continue.",
                embed=self.tutorial_view.make_embed(),
                view=self.tutorial_view,
            )
        else:
            _, _, _, hint = EXERCISES[self.kind]
            await interaction.response.send_message(
                f"Not quite. {hint} You can try again or skip this step.",
                ephemeral=True,
            )


class TutorialView(discord.ui.View):
    def __init__(self, section: str, owner_id: int):
        super().__init__(timeout=600)
        self.section = section
        self.owner_id = owner_id
        self.page = 0
        self.exercise_passed = False
        self.message = None
        self._build_buttons()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "These tutorial controls belong to the person who started the tutorial.",
                ephemeral=True,
            )
            return False
        return True

    @property
    def steps(self):
        return TUTORIALS[self.section]["steps"]

    def _build_buttons(self) -> None:
        self.clear_items()
        step = self.steps[self.page]
        exercise = step.get("exercise") if isinstance(step, dict) else None

        if self.section == "general":
            select = discord.ui.Select(
                placeholder="Choose a tutorial...",
                min_values=1,
                max_values=1,
                options=[
                    discord.SelectOption(label="Music", value="music", description="Playback and queue controls"),
                    discord.SelectOption(label="Playlists", value="playlists", description="Create and manage playlists"),
                    discord.SelectOption(label="Favourite songs", value="favlist", description="Save and play favourites"),
                    discord.SelectOption(label="Recommendations", value="recommendations", description="Discover and rate music"),
                    discord.SelectOption(label="AI features", value="ai", description="Chat, AI Help and research"),
                    discord.SelectOption(label="Path of Steel", value="pos", description="Discord-native RPG"),
                ],
                row=0,
            )
            select.callback = self.select_section
            self.add_item(select)

        if exercise:
            try_button = discord.ui.Button(
                label="Try it",
                style=discord.ButtonStyle.success,
                row=1,
            )
            try_button.callback = self.try_exercise
            self.add_item(try_button)

        previous = discord.ui.Button(
            label="Previous",
            style=discord.ButtonStyle.secondary,
            disabled=self.page == 0,
            row=2,
        )
        previous.callback = self.previous_page
        self.add_item(previous)

        next_button = discord.ui.Button(
            label="Next",
            style=discord.ButtonStyle.primary,
            disabled=self.page >= len(self.steps) - 1,
            row=2,
        )
        next_button.callback = self.next_page
        self.add_item(next_button)

        skip = discord.ui.Button(
            label="Skip",
            style=discord.ButtonStyle.secondary,
            disabled=self.page >= len(self.steps) - 1,
            row=2,
        )
        skip.callback = self.next_page
        self.add_item(skip)

        if self.section != "general":
            general = discord.ui.Button(
                label="General",
                style=discord.ButtonStyle.secondary,
                row=3,
            )
            general.callback = self.open_section("general")
            self.add_item(general)

        if self.section == "music" and self.page == len(self.steps) - 1:
            for target, label in (
                ("playlists", "Playlists"),
                ("favlist", "Favlist"),
                ("recommendations", "Recommendations"),
            ):
                button = discord.ui.Button(
                    label=label,
                    style=discord.ButtonStyle.success,
                    row=4,
                )
                button.callback = self.open_section(target)
                self.add_item(button)

        if self.page == len(self.steps) - 1:
            finish = discord.ui.Button(
                label="Finish",
                style=discord.ButtonStyle.danger,
                row=3,
            )
            finish.callback = self.finish
            self.add_item(finish)

    def make_embed(self) -> discord.Embed:
        tutorial = TUTORIALS[self.section]
        step = self.steps[self.page]
        if isinstance(step, dict):
            title = step["title"]
            description = step["description"]
            exercise = step.get("exercise")
        else:
            title, description = step
            exercise = None

        embed = discord.Embed(
            title=f"Missu Tutorial · {tutorial['title']}",
            description=f"## {title}\n{description}",
            color=discord.Color.blurple(),
        )
        if exercise:
            _, _, exercise_prompt, _ = EXERCISES[exercise]
            embed.add_field(
                name="Optional exercise",
                value=f"**Task:** {exercise_prompt}\nPress **Try it** to enter your answer, or **Skip** to continue.",
                inline=False,
            )
        embed.set_footer(
            text=f"Step {self.page + 1} of {len(self.steps)} · Section: {self.section}"
        )
        return embed

    async def _refresh(self, interaction: discord.Interaction, content=None) -> None:
        self._build_buttons()
        await interaction.response.edit_message(
            content=content,
            embed=self.make_embed(),
            view=self,
        )

    async def previous_page(self, interaction: discord.Interaction) -> None:
        self.page = max(0, self.page - 1)
        await self._refresh(interaction)

    async def next_page(self, interaction: discord.Interaction) -> None:
        self.page = min(len(self.steps) - 1, self.page + 1)
        await self._refresh(interaction)

    async def try_exercise(self, interaction: discord.Interaction) -> None:
        step = self.steps[self.page]
        await interaction.response.send_modal(ExerciseModal(self, step["exercise"]))

    async def select_section(self, interaction: discord.Interaction) -> None:
        self.section = interaction.data["values"][0]
        self.page = 0
        self.exercise_passed = False
        await self._refresh(interaction)

    def open_section(self, section: str):
        async def callback(interaction: discord.Interaction) -> None:
            self.section = section
            self.page = 0
            self.exercise_passed = False
            await self._refresh(interaction)
        return callback

    async def finish(self, interaction: discord.Interaction) -> None:
        self.stop()
        self.clear_items()
        await interaction.response.edit_message(
            content="Tutorial finished. You can start another one any time with `/tutorial`.",
            embed=None,
            view=None,
        )

    async def on_timeout(self) -> None:
        self.stop()
        for item in self.children:
            item.disabled = True
        if self.message is not None:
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
            "Example: `uwu tutorial general` or `/tutorial section: general`."
        )
        return

    view = TutorialView(section, message.author.id)
    sent_message = await message.channel.send(embed=view.make_embed(), view=view)
    view.message = sent_message
