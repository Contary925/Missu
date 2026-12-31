import discord


class ConfirmationView(discord.ui.View):
    def __init__(self, owner_id):
        super().__init__(timeout=30)
        self.owner_id = owner_id
        self.result = 0
        self.message = None

    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "Only the command author can confirm this action.",
                ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(label="Confirm", emoji="✅", style=discord.ButtonStyle.success)
    async def confirm(self, interaction, button):
        self.result = 1
        await interaction.response.edit_message(view=None)
        self.stop()

    @discord.ui.button(label="Decline", emoji="❌", style=discord.ButtonStyle.danger)
    async def decline(self, interaction, button):
        self.result = 0
        await interaction.response.edit_message(view=None)
        self.stop()

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass


async def check_confirmation(message, client, bot_message):
    confirmation = ConfirmationView(message.author.id)
    confirmation.message = bot_message
    await bot_message.edit(view=confirmation)
    timed_out = await confirmation.wait()
    if timed_out:
        await message.channel.send("Action declined - no confirmation received.")
        return 0
    return confirmation.result
