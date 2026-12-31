"""Metadata for commands whose interfaces are being prepared for Slash Commands.

Handlers remain in their existing modules. This module deliberately contains no
Discord interaction code and does not enable Slash registration by itself.
"""

COMMAND_METADATA = {
    "ping": {
        "description": "Check Missu's response or inspect a website.",
    },
    "play": {
        "description": "Play a song or start a music source.",
        "guild_only": True,
    },
    "skip": {
        "description": "Skip the currently playing track.",
        "guild_only": True,
    },
    "stop": {
        "description": "Stop playback and clear the active music session.",
        "guild_only": True,
    },
    "pause": {
        "description": "Pause the current track.",
        "guild_only": True,
    },
    "resume": {
        "description": "Resume paused playback.",
        "guild_only": True,
    },
    "queue": {
        "description": "Show the current music queue.",
        "guild_only": True,
    },
    "now playing": {
        "description": "Show information about the current track.",
        "guild_only": True,
    },
    "volume": {
        "description": "Change the server music volume.",
        "guild_only": True,
        "required_permissions": ("manage_guild",),
    },
    "silent": {
        "description": "Toggle silent music playback mode.",
        "guild_only": True,
        "required_permissions": ("manage_guild",),
    },
}
