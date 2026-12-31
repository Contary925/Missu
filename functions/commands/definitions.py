"""Metadata for commands whose interfaces are being prepared for Slash Commands.

Handlers remain in their existing modules. This module deliberately contains no
Discord interaction code and does not enable Slash registration by itself.
"""

from .registry import CommandChoice, CommandOption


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
    "alias add": {
        "description": "Create one or more personal aliases.",
        "slash_enabled": True,
        "slash_path": ("alias", "add"),
        "options": (
            CommandOption(name="names", description="Alias names, separated by commas.", required=True),
            CommandOption(name="value", description="Text or user mention the aliases should represent.", required=True),
        ),
    },
    "alias remove": {
        "description": "Remove a personal alias.",
        "slash_enabled": True,
        "slash_path": ("alias", "remove"),
        "options": (
            CommandOption(name="name", description="Alias to remove.", required=True),
        ),
    },
    "alias list": {
        "description": "Show your personal aliases.",
        "slash_enabled": True,
        "slash_path": ("alias", "list"),
    },
    "commandalias": {
        "description": "Manage personal full-command aliases.",
        "slash_enabled": True,
        "slash_path": ("command-alias",),
        "options": (
            CommandOption(
                name="action",
                description="Action to perform.",
                choices=(
                    CommandChoice("View", "view"),
                    CommandChoice("Create", "create"),
                    CommandChoice("Delete", "delete"),
                ),
                required=True,
            ),
            CommandOption(name="name", description="Alias name (for create or delete)."),
            CommandOption(name="command", description="Command text (for create)."),
        ),
    },
    "perms set": {
        "description": "Change a user's Missu access level.",
        "slash_enabled": True,
        "slash_path": ("permissions", "set"),
        "options": (
            CommandOption(name="user", description="User whose access level should change.", option_type="user", required=True),
            CommandOption(
                name="access_level",
                description="Access level to assign.",
                choices=(
                    CommandChoice("Default", "default"),
                    CommandChoice("Administrator", "administrator"),
                ),
                required=True,
            ),
        ),
    },
    "gif add": {
        "description": "Add a GIF for an interaction type.",
        "slash_enabled": True,
        "slash_path": ("gif", "add"),
        "options": (
            CommandOption(
                name="type",
                description="Interaction type.",
                choices=(
                    CommandChoice("Hug", "hug"),
                    CommandChoice("Pat", "pat"),
                    CommandChoice("Kiss", "kiss"),
                    CommandChoice("Bite", "bite"),
                    CommandChoice("Lick", "lick"),
                    CommandChoice("Bonk", "bonk"),
                ),
                required=True,
            ),
            CommandOption(name="url", description="GIF URL.", required=True),
        ),
    },
    "gif remove": {
        "description": "Remove a GIF by its list index.",
        "slash_enabled": True,
        "slash_path": ("gif", "remove"),
        "options": (
            CommandOption(
                name="type",
                description="Interaction type.",
                choices=(
                    CommandChoice("Hug", "hug"),
                    CommandChoice("Pat", "pat"),
                    CommandChoice("Kiss", "kiss"),
                    CommandChoice("Bite", "bite"),
                    CommandChoice("Lick", "lick"),
                    CommandChoice("Bonk", "bonk"),
                ),
                required=True,
            ),
            CommandOption(name="index", description="GIF index from the list.", option_type="integer", min_value=1, required=True),
        ),
    },
    "gif list": {
        "description": "List GIFs for an interaction type.",
        "slash_enabled": True,
        "slash_path": ("gif", "list"),
        "options": (
            CommandOption(
                name="type",
                description="Interaction type.",
                choices=(
                    CommandChoice("Hug", "hug"),
                    CommandChoice("Pat", "pat"),
                    CommandChoice("Kiss", "kiss"),
                    CommandChoice("Bite", "bite"),
                    CommandChoice("Lick", "lick"),
                    CommandChoice("Bonk", "bonk"),
                ),
                required=True,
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
