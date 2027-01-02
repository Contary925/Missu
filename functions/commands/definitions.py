"""Metadata for commands whose interfaces are being prepared for Slash Commands.

Handlers remain in their existing modules. This module deliberately contains no
Discord interaction code and does not enable Slash registration by itself.
"""

from .registry import CommandChoice, CommandOption


COMMAND_METADATA = {
    "ping": {
        "description": "Check Missu's response or inspect a website.",
        "slash_enabled": True,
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
    "tutorial": {
        "description": "Start an interactive tutorial for a Missu feature.",
        "slash_enabled": True,
        "slash_path": ("tutorial",),
        "options": (
            CommandOption(
                name="section",
                description="Tutorial section to open.",
                required=True,
                choices=(
                    CommandChoice("General overview", "general"),
                    CommandChoice("Music", "music"),
                    CommandChoice("Playlists", "playlists"),
                    CommandChoice("Favourite songs", "favlist"),
                    CommandChoice("Recommendations", "recommendations"),
                    CommandChoice("AI features", "ai"),
                    CommandChoice("Path of Steel", "pos"),
                ),
            ),
        ),
    },
    "play": {
        "description": "Search for and play a song or video.",
        "defer": True,
        "guild_only": True,
        "slash_enabled": True,
        "slash_path": ("play", "search"),
        "options": (
            CommandOption(name="query", description="Song name, YouTube URL, or np for now playing.", option_type="string", required=True, autocomplete=True),
            CommandOption(name="shuffle", description="Shuffle search results.", option_type="boolean"),
            CommandOption(name="pushing", description="Add selected songs to play next.", option_type="boolean"),
            CommandOption(name="pinning", description="Pin selected songs in the queue.", option_type="boolean"),
            CommandOption(name="select", description="Show multiple search results to choose from.", option_type="boolean"),
            CommandOption(name="select_limit", description="Number of search results to show (1-10).", option_type="integer", min_value=1, max_value=10),
        ),
    },
    "play recommendations": {
        "description": "Generate personalized music recommendations.",
        "defer": True, "guild_only": True, "slash_enabled": True,
        "slash_path": ("play", "recommendations"),
        "options": (
            CommandOption(name="playlists", description="Optional comma-separated playlists to use as seeds.", autocomplete=True),
            CommandOption(name="pushing", description="Add recommendations to play next.", option_type="boolean"),
            CommandOption(name="pinning", description="Pin recommendations in the queue.", option_type="boolean"),
            CommandOption(name="temperature", description="Seed selection temperature (0-100).", option_type="integer", min_value=0, max_value=100),
        ),
    },
    "play random": {
        "description": "Play up to 20 randomly selected saved songs.",
        "defer": True, "guild_only": True, "slash_enabled": True,
        "slash_path": ("play", "random"),
        "options": (
            CommandOption(name="temperature", description="Rating influence (0-100).", option_type="integer", min_value=0, max_value=100),
            CommandOption(name="pushing", description="Add songs to play next.", option_type="boolean"),
            CommandOption(name="pinning", description="Pin songs in the queue.", option_type="boolean"),
        ),
    },
    "play everything": {
        "description": "Play all saved songs, optionally excluding collections.",
        "defer": True, "guild_only": True, "slash_enabled": True,
        "slash_path": ("play", "everything"),
        "options": (
            CommandOption(name="excluded", description="Comma-separated playlist names to exclude; supports favlist.", autocomplete=True),
            CommandOption(name="shuffle", description="Shuffle the saved songs.", option_type="boolean"),
            CommandOption(name="pushing", description="Add songs to play next.", option_type="boolean"),
            CommandOption(name="pinning", description="Pin songs in the queue.", option_type="boolean"),
        ),
    },
    "skip": {
        "description": "Skip the currently playing track.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("skip",),
    },
    "stop": {
        "description": "Stop playback and clear the active music session.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("stop",),
    },
    "pause": {
        "description": "Pause the current track.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("pause",),
    },
    "resume": {
        "description": "Resume paused playback.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("resume",),
    },
    "queue": {
        "description": "Show the current music queue.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("queue",),
        "options": (
            CommandOption(name="remove", description="Queue position or last.", option_type="string"),
        ),
    },
    "now playing": {
        "description": "Show the interactive player for the current track.",
        "slash_enabled": True,
        "defer": True,
        "guild_only": True,
        "slash_path": ("music", "now-playing"),
    },
    "link": {
        "description": "Get the current track link or search for a song link.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("music", "link"),
        "options": (
            CommandOption(name="query", description="Song or URL to search for; omit for the current track."),
        ),
    },
    "lyrics": {
        "description": "Find a song on Genius and open its lyrics.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("music", "lyrics"),
        "options": (
            CommandOption(name="query", description="Song and artist; use np for the currently playing track."),
        ),
    },
    "volume": {
        "description": "Change the server music volume.",
        "slash_enabled": True,
        "guild_only": True,
        "required_permissions": ("manage_guild",),
        "defer": True,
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
    "react add": {
        "description": "Add an automatic reaction for matching messages.",
        "slash_enabled": True,
        "slash_path": ("react", "add"),
        "options": (
            CommandOption(name="text", description="Text that triggers the reaction.", required=True),
            CommandOption(name="emoji", description="Emoji to react with.", required=True),
            CommandOption(name="global_scope", description="Apply the reaction to all users (administrator only)."),
        ),
    },
    "react remove": {
        "description": "Remove an automatic reaction.",
        "slash_enabled": True,
        "slash_path": ("react", "remove"),
        "options": (
            CommandOption(name="text", description="Text whose reaction should be removed.", required=True),
            CommandOption(name="global_scope", description="Remove a global reaction (administrator only)."),
        ),
    },
    "react list": {
        "description": "Show your automatic reactions.",
        "slash_enabled": True,
        "slash_path": ("react", "list"),
    },
    "react listall": {
        "description": "Show global automatic reactions.",
        "slash_enabled": True,
        "slash_path": ("react", "list-all"),
    },
    "reply add": {
        "description": "Add an automatic reply for matching messages.",
        "slash_enabled": True,
        "slash_path": ("reply", "add"),
        "options": (
            CommandOption(name="text", description="Text that triggers the reply.", required=True),
            CommandOption(name="response", description="Reply text.", required=True),
            CommandOption(name="global", description="Apply the reply to all users (administrator only)."),
        ),
    },
    "reply remove": {
        "description": "Remove an automatic reply.",
        "slash_enabled": True,
        "slash_path": ("reply", "remove"),
        "options": (
            CommandOption(name="text", description="Text whose reply should be removed.", required=True),
            CommandOption(name="global", description="Remove a global reply (administrator only)."),
        ),
    },
    "reply list": {
        "description": "Show your automatic replies.",
        "slash_enabled": True,
        "slash_path": ("reply", "list"),
    },
    "reply listall": {
        "description": "Show global automatic replies.",
        "slash_enabled": True,
        "slash_path": ("reply", "list-all"),
    },
    "shuffle": {
        "description": "Shuffle the current music queue.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("shuffle",),
    },
    "push": {
        "description": "Move a queued song to play next or add a song by search.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("push",),
        "options": (
            CommandOption(name="target", description="Queue position, 'last', or a song search.", required=True),
            CommandOption(name="shuffle", description="Shuffle songs when adding a search result.", option_type="boolean"),
        ),
    },
    "playnum": {
        "description": "Play a song from the queue by its position.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("music", "play-number"),
        "options": (
            CommandOption(name="index", description="Queue position or last.", option_type="string", required=True),
        ),
    },
    "favlist": {
        "description": "View and manage your favourite songs.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("music", "favlist"),
        "options": (
            CommandOption(name="action", description="Action to perform.", choices=(
                CommandChoice("View", "view"),
                CommandChoice("Clear", "clear"),
                CommandChoice("Add song", "add"),
                CommandChoice("Remove song", "remove"),
                CommandChoice("Browse another user's favlist", "browse"),
            )),
            CommandOption(
                name="query",
                description="Song/URL to add; use 'np' for now playing. Favlist index to remove.",
                autocomplete=True,
            ),
            CommandOption(name="user", description="User whose favlist you want to browse.", option_type="user"),
        ),
    },
    "repeat": {
        "description": "Repeat the currently playing song.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("music", "repeat"),
        "options": (
            CommandOption(name="count", description="Number of additional repeats (1-10).", option_type="integer", min_value=1, max_value=10),
        ),
    },
    "play favlist": {
        "description": "Play songs from your favourite list.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("playfav",),
        "options": (
            CommandOption(name="shuffle", description="Shuffle the favourite songs.", option_type="boolean"),
            CommandOption(name="pushing", description="Add favourite songs to play next.", option_type="boolean"),
            CommandOption(name="pinning", description="Pin favourite songs in the queue.", option_type="boolean"),
        ),
    },
    "pin": {
        "description": "Pin a queued song so it stays in the queue.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("music", "pin"),
        "options": (
            CommandOption(name="target", description="Queue position, 'last', or a song search.", required=True),
            CommandOption(name="shuffle", description="Shuffle songs when adding a search result.", option_type="boolean"),
        ),
    },
    "unpin": {
        "description": "Remove the pin from a queued song.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("music", "unpin"),
        "options": (
            CommandOption(name="index", description="Queue position or 'last'.", required=True),
        ),
    },
    "restart": {
        "description": "Replay the currently playing song.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("music", "restart"),
    },
    "like": {
        "description": "Increase the current song's recommendation rating.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("music", "like"),
    },
    "dislike": {
        "description": "Reduce the current song's recommendation rating.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("music", "dislikе"), #this is a russian Е. Blame discord for showing "dislike" first when people search for "like"
    },
    "hug": {
        "description": "Send an interaction to another user.",
        "slash_enabled": True,
        "slash_path": ("interact", "hug"),
        "options": (
            CommandOption(name="user", description="User to interact with.", option_type="user", required=True),
        ),
    },
    "kiss": {
        "description": "Send an interaction to another user.",
        "slash_enabled": True,
        "slash_path": ("interact", "kiss"),
        "options": (
            CommandOption(name="user", description="User to interact with.", option_type="user", required=True),
        ),
    },
    "boop": {
        "description": "Send this interaction.",
        "slash_enabled": True,
        "slash_path": ("interact", "boop"),
        "options": (),
    },
    "bite": {
        "description": "Send an interaction to another user.",
        "slash_enabled": True,
        "slash_path": ("interact", "bite"),
        "options": (
            CommandOption(name="user", description="User to interact with.", option_type="user", required=True),
        ),
    },
    "pat": {
        "description": "Send an interaction to another user.",
        "slash_enabled": True,
        "slash_path": ("interact", "pat"),
        "options": (
            CommandOption(name="user", description="User to interact with.", option_type="user", required=True),
        ),
    },
    "spank": {
        "description": "Send an interaction to another user.",
        "slash_enabled": True,
        "slash_path": ("interact", "spank"),
        "options": (
            CommandOption(name="user", description="User to interact with.", option_type="user", required=True),
        ),
    },
    "lick": {
        "description": "Send this interaction.",
        "slash_enabled": True,
        "slash_path": ("interact", "lick"),
        "options": (),
    },
    "bonk": {
        "description": "Send an interaction to another user.",
        "slash_enabled": True,
        "slash_path": ("interact", "bonk"),
        "options": (
            CommandOption(name="user", description="User to interact with.", option_type="user", required=True),
        ),
    },
    "playlist": {
        "description": "Playlist commands.",
        "slash_enabled": False,
        "guild_only": True,
    },
    "playlist create": {
        "description": "Create a playlist.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("playlist", "create"),
        "options": (CommandOption(name="name", description="New playlist name.", required=True),),
    },
    "playlist set default": {
        "description": "Set your default playlist.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("playlist", "set-default"),
        "options": (CommandOption(name="name", description="Playlist to use by default.", required=True, autocomplete=True),),
    },
    "playlist add": {
        "description": "Add a song to a playlist.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("playlist", "add"),
        "options": (
            CommandOption(name="name", description="Target playlist.", required=True, autocomplete=True),
            CommandOption(name="query", description="Song name, URL, or np for now playing.", required=True, autocomplete=True),
        ),
    },
    "playlist remove": {
        "description": "Remove a song from a playlist.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("playlist", "remove"),
        "options": (
            CommandOption(name="name", description="Target playlist.", required=True, autocomplete=True),
            CommandOption(name="query", description="Song index, name, URL, or np.", required=True),
        ),
    },
    "playlist rename": {
        "description": "Rename one of your playlists.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("playlist", "rename"),
        "options": (
            CommandOption(name="name", description="Playlist to rename.", required=True, autocomplete=True),
            CommandOption(name="new_name", description="New playlist name.", required=True),
        ),
    },
    "playlist delete": {
        "description": "Delete a playlist.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("playlist", "delete"),
        "options": (CommandOption(name="name", description="Playlist to delete.", required=True, autocomplete=True),),
    },
    "playlist play": {
        "description": "Play a playlist.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("playlist", "play"),
        "options": (
            CommandOption(name="name", description="Playlist to play.", required=True, autocomplete=True),
            CommandOption(name="shuffle", description="Shuffle songs.", option_type="boolean"),
        ),
    },
    "playlist play many": {
        "description": "Play multiple playlists.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("playlist", "play-many"),
        "options": (
            CommandOption(name="names", description="Playlist names, separated by commas.", required=True, autocomplete=True),
            CommandOption(name="shuffle", description="Shuffle songs.", option_type="boolean"),
        ),
    },
    "playlist push": {
        "description": "Push a playlist into the queue.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("playlist", "push"),
        "options": (
            CommandOption(name="name", description="Playlist to push.", required=True, autocomplete=True),
            CommandOption(name="shuffle", description="Shuffle songs.", option_type="boolean"),
        ),
    },
    "playlist pin": {
        "description": "Pin a playlist to play next.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("playlist", "pin"),
        "options": (
            CommandOption(name="name", description="Playlist to pin.", required=True, autocomplete=True),
            CommandOption(name="shuffle", description="Shuffle songs.", option_type="boolean"),
        ),
    },
    "playlist show": {
        "description": "Show a playlist.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("playlist", "show"),
        "options": (CommandOption(name="name", description="Playlist to show.", required=True, autocomplete=True),),
    },
    "playlist showall": {
        "description": "List your playlists.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("playlist", "show-all"),
    },
    "playlist visibility": {
        "description": "Set whether others can browse your playlists.",
        "slash_enabled": True,
        "guild_only": True,
        "slash_path": ("playlist", "visibility"),
        "options": (CommandOption(name="value", description="Allow or deny browsing.", choices=(CommandChoice("On", "on"), CommandChoice("Off", "off")), required=True),),
    },
    "playlist browse": {
        "description": "Browse another user's playlists.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("playlist", "browse"),
        "options": (
            CommandOption(name="user", description="User whose playlists to browse.", option_type="user", required=True),
            CommandOption(name="name", description="Specific playlist; omit to list all.", autocomplete=True),
        ),
    },
    "playlist copy": {
        "description": "Copy a playlist from another user.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("playlist", "copy"),
        "options": (
            CommandOption(name="user", description="User to copy from.", option_type="user", required=True),
            CommandOption(name="name", description="Source playlist.", required=True, autocomplete=True),
            CommandOption(name="new_name", description="Optional name for your copy."),
        ),
    },
    "playlist merge": {
        "description": "Merge two of your playlists into a new playlist.",
        "slash_enabled": True,
        "guild_only": True,
        "defer": True,
        "slash_path": ("playlist", "merge"),
        "options": (
            CommandOption(name="name1", description="First source playlist.", required=True, autocomplete=True),
            CommandOption(name="name2", description="Second source playlist.", required=True, autocomplete=True),
            CommandOption(name="new_name", description="Name for the merged playlist.", required=True),
            CommandOption(name="delete_sources", option_type="boolean", description="Delete both source playlists after merging."),
        ),
    },
    "playlist default": {
        "description": "Play or set your default playlist.",
        "slash_enabled": False,
        "guild_only": True,
        "defer": True,
        "slash_path": ("music", "playlist-default"),
        "options": (
            CommandOption(name="set_name", description="New default playlist name; omit to play the current default."),
            CommandOption(name="shuffle", option_type="boolean", description="Shuffle the default playlist."),
        ),
    },
    "shutdown": {
        "description": "Shut down the Missu bot (bot owner only).",
        "slash_enabled": True,
        "defer": True,
        "ephemeral": True,
        "slash_path": ("admin", "shutdown"),
    },
    "gitpush": {
        "description": "Save and synchronize Missu data with GitHub (bot owner only).",
        "slash_enabled": True,
        "defer": True,
        "ephemeral": True,
        "slash_path": ("admin", "git-sync"),
    },
    "reboot": {
        "description": "Restart Missu (administrator only).",
        "slash_enabled": True,
        "defer": True,
        "ephemeral": True,
        "slash_path": ("admin", "reboot"),
    },
    "perms": {
        "description": "Show permission-management usage (bot owner only).",
        "slash_enabled": True,
        "ephemeral": True,
        "slash_path": ("permissions", "help"),
    },
    "alias": {
        "description": "Show personal alias command usage.",
        "slash_enabled": True,
        "slash_path": ("alias", "help"),
    },
    "gif": {
        "description": "Show GIF management command usage.",
        "slash_enabled": True,
        "slash_path": ("gif", "help"),
    },
    "react": {
        "description": "Show automatic reaction command usage.",
        "slash_enabled": True,
        "slash_path": ("react", "help"),
    },
    "reply": {
        "description": "Show automatic reply command usage.",
        "slash_enabled": True,
        "slash_path": ("reply", "help"),
    },
    "help": {
        "description": "Show Missu's command overview.",
        "slash_enabled": True,
        "slash_path": ("help", "overview"),
    },
    "help alias": {
        "description": "Explain personal aliases.",
        "slash_enabled": True,
        "slash_path": ("help", "alias"),
    },
    "help interactions": {
        "description": "Explain user interaction commands.",
        "slash_enabled": True,
        "slash_path": ("help", "interactions"),
    },
    "help gifs": {
        "description": "Explain GIF management.",
        "slash_enabled": True,
        "slash_path": ("help", "gifs"),
    },
    "help react": {
        "description": "Explain automatic reactions.",
        "slash_enabled": True,
        "slash_path": ("help", "reactions"),
    },
    "help reply": {
        "description": "Explain automatic replies.",
        "slash_enabled": True,
        "slash_path": ("help", "replies"),
    },
    "help music": {
        "description": "Explain music commands.",
        "slash_enabled": True,
        "slash_path": ("help", "music"),
    },
    "help favlist": {
        "description": "Explain favourite-list commands.",
        "slash_enabled": True,
        "slash_path": ("help", "favlist"),
    },
    "help playlists": {
        "description": "Explain playlist commands.",
        "slash_enabled": True,
        "slash_path": ("help", "playlists"),
    },
    "help lyrics": {
        "description": "Explain lyrics search.",
        "slash_enabled": True,
        "slash_path": ("help", "lyrics"),
    },
    "help ai": {
        "description": "Explain AI assistant commands.",
        "slash_enabled": True,
        "slash_path": ("help", "ai"),
    },
    "help misc": {
        "description": "Explain miscellaneous commands.",
        "slash_enabled": True,
        "slash_path": ("help", "misc"),
    },
    "help admin": {
        "description": "Explain administration commands.",
        "slash_enabled": True,
        "slash_path": ("help", "admin"),
    },
    "help commandalias": {
        "description": "Explain full-command aliases.",
        "slash_enabled": True,
        "slash_path": ("help", "command-alias"),
    },
    "help emoji": {
        "description": "Explain custom emoji aliases.",
        "slash_enabled": True,
        "slash_path": ("help", "emoji"),
    },
    "help recommendations": {
        "description": "Explain personalized music recommendations.",
        "slash_enabled": True,
        "slash_path": ("help", "recommendations"),
    },
    "help profile": {
        "description": "Explain music profiles.",
        "slash_enabled": True,
        "slash_path": ("help", "profile"),
    },
    "help ru": {
        "description": "Показать обзор возможностей Missu на русском языке.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "overview"),
    },
    "help ru музыка": {
        "description": "Справка по музыкальным командам.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "music"),
    },
    "help ru фавлист": {
        "description": "Справка по избранным песням.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "favlist"),
    },
    "help ru плейлисты": {
        "description": "Справка по плейлистам.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "playlists"),
    },
    "help ru текст": {
        "description": "Справка по поиску текстов песен.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "lyrics"),
    },
    "help ru ии": {
        "description": "Справка по ИИ-командам.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "ai"),
    },
    "help ru реакции": {
        "description": "Справка по автоматическим реакциям.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "reactions"),
    },
    "help ru ответы": {
        "description": "Справка по автоматическим ответам.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "replies"),
    },
    "help ru разное": {
        "description": "Справка по прочим командам.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "misc"),
    },
    "help ru админ": {
        "description": "Справка по административным командам.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "admin"),
    },
    "help ru алиасы": {
        "description": "Справка по личным алиасам.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "aliases"),
    },
    "help ru взаимодействия": {
        "description": "Справка по командам взаимодействия.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "interactions"),
    },
    "help ru гиф": {
        "description": "Справка по GIF.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "gifs"),
    },
    "help ru командные алиасы": {
        "description": "Справка по алиасам команд.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "command-alias"),
    },
    "help ru стики": {
        "description": "Справка по emoji.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "emoji"),
    },
    "help ru рекомендации": {
        "description": "Справка по музыкальным рекомендациям.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "recommendations"),
    },
    "help ru профиль": {
        "description": "Справка по музыкальному профилю.",
        "slash_enabled": True,
        "slash_path": ("help-ru", "profile"),
    },
    "ai": {
        "description": "Chat with Missu's AI assistant and manage dialogues.",
        "slash_enabled": True,
        "defer": True,
        "slash_path": ("ai", "chat"),
        "options": (
            CommandOption(
                name="action",
                description="Chat or manage the selected dialogue.",
                choices=(
                    CommandChoice("Ask", "ask"),
                    CommandChoice("Clear dialogue", "clear"),
                    CommandChoice("View history", "view"),
                    CommandChoice("Browse dialogues", "browse"),
                    CommandChoice("Switch dialogue", "switch"),
                ),
            ),
            CommandOption(name="query", description="Prompt or dialogue name, depending on the action."),
            CommandOption(
                name="image",
                description="Image to include with your AI prompt.",
                option_type="attachment",
            ),
        ),
    },
    "ai help": {
        "description": "Ask Missu's AI assistant about bot commands and features.",
        "slash_enabled": True,
        "defer": True,
        "slash_path": ("ai", "help"),
        "options": (
            CommandOption(
                name="query",
                description="Question about Missu; leave empty for an introduction.",
            ),
        ),
    },
    "deepseek": {
        "description": "Ask the AI assistant to research a question, optionally with an image.",
        "slash_enabled": True,
        "defer": True,
        "slash_path": ("deepseek",),
        "options": (
            CommandOption(name="query", description="Question or research task.", required=True),
            CommandOption(
                name="image",
                description="Image to include with your research request.",
                option_type="attachment",
            ),
        ),
    },
    "f": {
        "description": "Start a 15-second Press F to pay respects event.",
        "slash_enabled": True,
        "defer": True,
        "slash_path": ("misc", "pay-respects"),
        "options": (
            CommandOption(name="subject", description="Who or what people are paying respects to.", required=True),
        ),
    },
    "emoji": {
        "description": "Manage your personal or server emoji aliases.",
        "slash_enabled": True,
        "slash_path": ("emoji",),
        "options": (
            CommandOption(
                name="action",
                description="Emoji action to perform.",
                choices=(
                    CommandChoice("Add", "add"),
                    CommandChoice("Remove", "remove"),
                    CommandChoice("Show", "show"),
                ),
                required=True,
            ),
            CommandOption(
                name="value",
                description="Custom emoji to add or alias to remove.",
            ),
            CommandOption(
                name="server_wide",
                description="Apply the action to server-wide emoji aliases (requires Manage Messages).",
                option_type="boolean",
            ),
        ),
    },
    "sticker": {
        "description": "Manage personal or server emoji aliases.",
        "slash_enabled": True,
        "slash_path": ("sticker",),
        "options": (
            CommandOption(
                name="action",
                description="Emoji action to perform.",
                choices=(
                    CommandChoice("Add", "add"),
                    CommandChoice("Remove", "remove"),
                    CommandChoice("Show", "show"),
                ),
                required=True,
            ),
            CommandOption(name="value", description="Custom emoji to add or alias to remove."),
            CommandOption(name="server_wide", description="Apply the action to server-wide aliases.", option_type="boolean"),
        ),
    },
    "choose": {
        "description": "Choose randomly from items or manage your choice lists.",
        "slash_enabled": True,
        "slash_path": ("choose",),
        "options": (
            CommandOption(name="action", description="List action; omit to choose from items.", choices=(
                CommandChoice("Create list", "create"),
                CommandChoice("Add items", "add"),
                CommandChoice("Remove items", "remove"),
                CommandChoice("Show lists", "show"),
            )),
            CommandOption(name="list_name", description="Name of the list."),
            CommandOption(name="items", description="Comma-separated items or choices."),
        ),
    },
    "pos": {
        "description": "Play Path of Steel, an interactive text RPG.",
        "defer": True,
        "slash_enabled": True,
        "slash_path": ("pos",),
        "ephemeral": True,
        "options": (
            CommandOption(
                name="action",
                description="Choose whether to start the game or edit game data.",
                choices=(
                    CommandChoice("Start or continue game", "play"),
                    CommandChoice("Add game data (bot owner only)", "add"),
                ),
            ),
        ),
    },
    "silent": {
        "description": "Toggle silent music playback mode.",
        "slash_enabled": True,
        "guild_only": True,
        "required_permissions": ("manage_guild",),
        "slash_path": ("settings", "silent"),
    },
    "profile": {
        "description": "View or refresh your music profile.",
        "slash_enabled": True,
        "defer": True,
        "guild_only": False,
        "slash_path": ("profile",),
        "options": (
            CommandOption(
                name="action",
                description="View the saved profile or refresh it manually.",
                choices=(
                    CommandChoice("View profile", "view"),
                    CommandChoice("Refresh profile", "refresh"),
                ),
            ),
        ),
    },
}
