"""Metadata for commands whose interfaces are being prepared for Slash Commands.

Handlers remain in their existing modules. This module deliberately contains no
Discord interaction code and does not enable Slash registration by itself.
"""

from .registry import CommandOption


COMMAND_METADATA = {
    "ping": {
        "description": "Check Missu's response or inspect a website.",
        "defer": True,
        "slash_path": ("ping",),
        "options": (
            CommandOption(
                name="target",
                description="Website URL to check (omit for bot latency).",
                option_type="string",
            ),
            CommandOption(
                name="success_message",
                description="Message to send when the monitored website is available.",
                option_type="string",
            ),
        ),
    },
    "play": {
        "description": "Play a song or start a music source.",
        "defer": True,
        "guild_only": True,
        "slash_path": ("music", "play"),
        "options": (
            CommandOption(
                name="query",
                description="Song, URL, or source: favlist, recommendations, random, everything.",
                option_type="string",
            ),
            CommandOption(
                name="shuffle",
                description="Shuffle the selected songs.",
                option_type="boolean",
            ),
            CommandOption(
                name="select",
                description="Choose a result from search results.",
                option_type="boolean",
            ),
            CommandOption(
                name="select_limit",
                description="Number of search results to show (1-10).",
                option_type="integer",
                min_value=1,
                max_value=10,
            ),
        ),
    },
    "skip": {
        "description": "Skip the currently playing track.",
        "guild_only": True,
        "slash_path": ("music", "skip"),
    },
    "stop": {
        "description": "Stop playback and clear the active music session.",
        "guild_only": True,
        "slash_path": ("music", "stop"),
    },
    "pause": {
        "description": "Pause the current track.",
        "guild_only": True,
        "slash_path": ("music", "pause"),
    },
    "resume": {
        "description": "Resume paused playback.",
        "guild_only": True,
        "slash_path": ("music", "resume"),
    },
    "queue": {
        "description": "Show the current music queue.",
        "guild_only": True,
        "slash_path": ("music", "queue"),
    },
    "now playing": {
        "description": "Show information about the current track.",
        "guild_only": True,
        "slash_path": ("music", "now-playing"),
    },
    "volume": {
        "description": "Change the server music volume.",
        "guild_only": True,
        "required_permissions": ("manage_guild",),
        "slash_path": ("settings", "volume"),
        "options": (
            CommandOption(
                name="value",
                description="Volume multiplier (0.0 to 2.0).",
                option_type="number",
                required=True,
                min_value=0.0,
                max_value=2.0,
            ),
        ),
    },
    "silent": {
        "description": "Toggle silent music playback mode.",
        "guild_only": True,
        "required_permissions": ("manage_guild",),
        "slash_path": ("settings", "silent"),
    },
}
