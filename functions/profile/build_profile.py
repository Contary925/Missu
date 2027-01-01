from classes.user import User
from functions.profile.build_music_profile import build_music_profile
import discord

async def build_profile(client, message, content):
    process_message = await message.channel.send("Building your profile...")
    user = User(message.author.id)
    music_genres, music_moods, music_description, music_stats = await build_music_profile(user)
    await process_message.delete()
    embed = discord.Embed(
        title="Music Profile",
        description=f"**{message.author.display_name}**",
        color=discord.Color.from_rgb(242, 190, 211),
    )
    if message.author.display_avatar:
        embed.set_thumbnail(url=message.author.display_avatar.url)
    embed.add_field(
        name="🎧 Music genres",
        value=" · ".join(music_genres) if music_genres else "Not enough data",
        inline=False
    )
    embed.add_field(
        name="🎭 Mood",
        value=" · ".join(music_moods) if music_moods else "Not enough data",
        inline=False
    )
    embed.add_field(
        name="✨ Music description",
        value=music_description,
        inline=False
    )
    embed.set_footer(text="Missu · Music Profile")
    await message.channel.send(embed=embed)