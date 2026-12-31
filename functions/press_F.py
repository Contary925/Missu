import asyncio
import discord


class RespectView(discord.ui.View):
    def __init__(self, message, subject):
        super().__init__(timeout=15)
        self.message = message
        self.subject = subject
        self.count = 0
        self.users = set()

    @discord.ui.button(label="Press F", emoji="🇫", style=discord.ButtonStyle.primary)
    async def pay_respects(self, interaction, button):
        user_id = interaction.user.id
        if user_id in self.users:
            return await interaction.response.send_message(
                "You've already paid your respects.",
                ephemeral=True,
            )

        self.users.add(user_id)
        self.count += 1
        await interaction.response.send_message(
            "Your respects have been counted.",
            ephemeral=True,
        )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        if self.message is not None:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass

    async def finish(self):
        if self.count == 0:
            result = f"Nobody paid their respects to **{self.subject}**. What a shame..."
        elif self.count == 1:
            result = f"One user has paid their respects to **{self.subject}**."
        else:
            result = f"{self.count} users have paid their respects to **{self.subject}**."
        await self.message.channel.send(result)


async def press_F(client, message, content):
    view = RespectView(message, content)
    view.message = await message.channel.send(
        f"Press F to pay respects to **{content}**.",
        view=view,
    )
    await view.wait()
    await view.finish()
