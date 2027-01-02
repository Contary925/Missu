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


def _build_profile_embed(author, music_genres, music_moods, music_description, music_stats, refresh_outcome):
    embed = discord.Embed(
        title="Music Profile",
        description=f"**{author.display_name}**",
        color=discord.Color.from_rgb(242, 190, 211),
    )
    if author.display_avatar:
        embed.set_thumbnail(url=author.display_avatar.url)
    embed.add_field(
        name="🎧 Music genres",
        value=" · ".join(music_genres) if music_genres else "Not enough data",
        inline=False,
    )
    embed.add_field(
        name="🎭 Mood",
        value=" · ".join(music_moods) if music_moods else "Not enough data",
        inline=False,
    )
    embed.add_field(
        name="✨ Music description",
        value=music_description,
        inline=False,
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
    return embed


class MusicProfileView(discord.ui.View):
    def __init__(self, owner):
        super().__init__(timeout=30 * 60)
        self.owner_id = owner.id
        self.owner = owner

    @discord.ui.button(
        label="Refresh profile",
        emoji="🔄",
        style=discord.ButtonStyle.secondary,
        custom_id="music_profile:refresh",
    )
    async def refresh_profile(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "Only the owner of this profile can refresh it.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            (
                music_genres,
                music_moods,
                music_description,
                music_stats,
                refresh_outcome,
            ) = await get_music_profile(User(self.owner_id), manual_refresh=True)

            if refresh_outcome == "cooldown":
                await interaction.edit_original_response(
                    content="You can refresh your music profile once per hour. Your saved profile is unchanged."
                )
                return

            embed = _build_profile_embed(
                self.owner,
                music_genres,
                music_moods,
                music_description,
                music_stats,
                refresh_outcome,
            )
            await interaction.message.edit(embed=embed, view=self)

            if refresh_outcome == "stale_fallback":
                message = "Profile generation failed. The previously saved profile is still displayed."
            elif refresh_outcome == "already_refreshed":
                message = "Your profile was updated moments ago. The latest version is displayed."
            else:
                message = "Your music profile has been refreshed."
            await interaction.edit_original_response(content=message)
        except Exception:
            await interaction.edit_original_response(
                content="Something went wrong while refreshing your profile. Please try again later."
            )
            raise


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
    except Exception:
        await process_message.edit(
            content="Something went wrong while loading your music profile."
        )
        raise

    embed = _build_profile_embed(
        message.author,
        music_genres,
        music_moods,
        music_description,
        music_stats,
        refresh_outcome,
    )
    await process_message.edit(
        content=None,
        embed=embed,
        view=MusicProfileView(message.author),
    )
