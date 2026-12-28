import discord

class RecommendationChoice(discord.ui.View):
    def __init__(self, author_id, found_count):
        super().__init__(timeout=60)

        self.author_id = author_id
        self.found_count = found_count
        self.result = None
        self.message = None

        if found_count:
            first_label = f"Keep {found_count} songs"
            first_choice = "keep"

            second_label = "Complete to 20"
            second_choice = "fallback"
        else:
            first_label = "Cancel"
            first_choice = "cancel"

            second_label = "Use fallback"
            second_choice = "fallback"

        first_button = discord.ui.Button(
            label=first_label,
            style=discord.ButtonStyle.secondary
        )
        second_button = discord.ui.Button(
            label=second_label,
            style=discord.ButtonStyle.success
        )

        async def first_callback(interaction):
            await self.choose(interaction, first_choice)

        async def second_callback(interaction):
            await self.choose(interaction, second_choice)

        first_button.callback = first_callback
        second_button.callback = second_callback

        self.add_item(first_button)
        self.add_item(second_button)

    async def interaction_check(self, interaction):
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "This confirmation isn't for you.",
                ephemeral=True
            )
            return False
        return True

    async def choose(self, interaction, choice):
        self.result = choice
        self.stop()

        await interaction.response.edit_message(
            content="Processing your choice...",
            view=None
        )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

        if self.message:
            try:
                await self.message.edit(
                    content="Recommendation selection timed out.",
                    view=None
                )
            except discord.HTTPException:
                pass

FALLBACK_GENRES = {
    "pop": "🎤 Pop",
    "rock": "🎸 Rock & Metal",
    "electronic": "🎹 Electronic",
    "hiphop": "🎧 Hip-hop & R&B",
    "indie": "🌿 Indie & Alternative",
    "jazz": "🎷 Jazz & Blues",
    "classical": "🎻 Classical & OST",
}

class FallbackGenreChoice(discord.ui.View):
    def __init__(self, author_id):
        super().__init__(timeout=60)

        self.author_id = author_id
        self.selected_genres = set()
        self.message = None
        self.confirmed = False

        for genre, label in FALLBACK_GENRES.items():
            button = discord.ui.Button(
                label=label,
                style=discord.ButtonStyle.secondary,
                row=0 if len(self.children) < 4 else 1
            )

            async def callback(interaction, genre=genre, button=button):
                if genre in self.selected_genres:
                    self.selected_genres.remove(genre)
                    button.style = discord.ButtonStyle.secondary
                else:
                    self.selected_genres.add(genre)
                    button.style = discord.ButtonStyle.success

                await interaction.response.edit_message(view=self)

            button.callback = callback
            self.add_item(button)

        continue_button = discord.ui.Button(
            label="Continue",
            emoji="▶️",
            style=discord.ButtonStyle.primary,
            row=2
        )
        continue_button.callback = self.continue_callback
        self.add_item(continue_button)

    async def interaction_check(self, interaction):
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "This selection isn't for you.",
                ephemeral=True
            )
            return False
        return True

    async def continue_callback(self, interaction):
        self.confirmed = True
        self.stop()
        await interaction.response.edit_message(
            content="Preparing recommendations...",
            view=None
        )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

        if self.message:
            try:
                await self.message.edit(
                    content="Genre selection timed out.",
                    view=None
                )
            except discord.HTTPException:
                pass