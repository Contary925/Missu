import discord
intents = discord.Intents.none()

intents.guilds = True
intents.guild_messages = True
intents.message_content = True
intents.voice_states = True
intents.dm_messages = True
intents.guild_reactions = True
intents.dm_reactions = True