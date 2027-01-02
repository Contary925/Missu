from classes.user import User
from functions.profile.profile_cache import get_music_profile
import discord


def _format_listening_time(total_seconds):
    total_seconds = max(0, int(total_seconds or 0))
    hours, remainder = divmod(total_seconds, 3600)
    minutes = remainder // 60
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


async def build_profile(client, message, content):
    manual_refresh = str(content or "").strip().casefold() in {
        "refresh", "update", "обновить"
    }
    process_message = await message.channel.send(
        "Refreshing your profile..." if manual_refresh else "Loading your profile..."
    )
    user = User(message.author.id)
    try:
        (
            music_genres,
            music_moods,
            music_description,
            music_stats,
            refresh_outcome,
        ) = await get_music_profile(user, manual_refresh=manual_refresh)
    finally:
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

    if music_stats:
        embed.add_field(
            name="📊 Listening statistics",
            value=(
                f"**Listening time:** {_format_listening_time(music_stats.get('total_listening_seconds'))}\n"
                f"**Playback sessions:** {music_stats.get('total_playbacks', 0)}\n"
                f"**Unique tracks:** {music_stats.get('unique_tracks', 0)}"
            ),
            inline=False,
        )

        top_tracks = music_stats.get("top_tracks", [])
        if top_tracks:
            top_tracks_text = "\n".join(
                f"**{index}.** {track['title']} — "
                f"{_format_listening_time(track['listened_seconds'])}"
                for index, track in enumerate(top_tracks, 1)
            )
            embed.add_field(
                name="🏆 Most listened tracks",
                value=top_tracks_text[:1024],
                inline=False,
            )

    if refresh_outcome == "cooldown":
        embed.set_footer(
            text="Manual refresh is available once per hour. Showing the saved profile."
        )
    elif refresh_outcome == "already_refreshed":
        embed.set_footer(
            text="Your profile was just updated. Showing the latest version."
        )
    elif refresh_outcome == "stale_fallback":
        embed.set_footer(
            text="Profile update failed. Showing the previously saved version."
        )
    else:
        embed.set_footer(text="Missu · Music Profile")

    await message.channel.send(embed=embed)
