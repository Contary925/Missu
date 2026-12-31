
import json
from pathlib import Path

WHITELIST = [
    # Main project documentation: overview of Missu's features,
    # supported commands, installation, configuration and user-facing behavior.
    "README.md",

    # Slash command definitions, including command paths, options,
    # choices and user-facing descriptions. This is the authoritative
    # source for the registered Slash interface.
    "functions/commands/definitions.py",

    # Builds Discord application commands from the shared definitions,
    # including option types and autocomplete behavior.
    "functions/commands/slash.py",

    # Command option/choice data structures used by the definitions.
    "functions/commands/registry.py",

    # Central command registry and dispatcher.
    # Use this file to resolve command names, aliases, argument routing,
    # and identify which handler implements a particular command.
    "functions/call_function.py",

    # AI mode routing and behavior, including Normal AI, Deep AI,
    # the dedicated AI Help entry point and dialogue-management actions.
    "functions/ai/ai_mode.py",

    # English user help.
    # Contains command descriptions, syntax, examples and explanations
    # of available features. Prefer this for English-language help questions.
    "functions/help.py",

    # Russian user help.
    # Russian command descriptions, aliases, syntax, examples and feature
    # explanations. Prefer this for Russian-language help questions.
    "functions/help_ru.py",

    # Main music subsystem: playback, queue operations, play routing,
    # recommendations/random-play entry points and playback behavior.
    "functions/music/music.py",

    # Track lookup and supported URL/search handling used by playback,
    # favlist, playlist, link and other music features.
    "functions/music/get_youtube_info.py",

    # Interactive search-result selection used by music playback.
    "functions/music/select_youtube_song.py",

    # Shared queue data model used by playback and queue commands.
    "classes/queue.py",

    # Confirmation prompts and user interaction helpers used by commands.
    "functions/check_confirmation.py",

    # Text parsing helper used by command handlers.
    "functions/cutword.py",

    # Voice connection recovery and playback watchdog behavior.
    "functions/music/watchdog.py",

    # Current-track link lookup.
    "functions/music/get_link.py",

    # Lyrics search and the 'np' current-track shortcut.
    "functions/music/find_lyrics.py",

    # Server-level music settings such as silent mode and volume.
    "functions/music/server_voice_settings.py",

    # Persistent user and guild settings consumed by commands.
    "classes/user.py",
    "classes/guild.py",

    # Remaining user-facing command implementations registered by the
    # central dispatcher: interactions, GIFs, reactions, replies,
    # aliases, emoji tools and miscellaneous features.
    "functions/interactions.py",
    "functions/gifs.py",
    "functions/react.py",
    "functions/reply.py",
    "functions/alias.py",
    "functions/full_command_alias.py",
    "functions/emojis/emojis.py",
    "functions/gamba.py",
    "functions/press_F.py",

    # Administrative command behavior, available for questions explicitly
    # asked from an authorized owner/administrator perspective.
    "functions/perms.py",
    "functions/ping.py",
    "functions/shutdown.py",
    "functions/reboot.py",

    # Optional Path of Steel integration exposed by the command dispatcher.
    "PoS/pos.py",

    # Playlist subsystem.
    # Handles playlist creation, deletion, editing, playback, sharing,
    # visibility and default-playlist behavior.
    # Consult this for playlist commands and their argument syntax.
    "functions/music/playlists.py",

    # Music selection and recommendation algorithms.
    # Contains weighted selection based on user ratings, random track
    # selection, YouTube Music radio retrieval, recommendation filtering
    # and fallback logic. Consult this for questions about how tracks
    # are selected, ranked or excluded.
    "functions/music/recommendations/recommendations.py",
]

PROJECT_ROOT = Path(__file__).resolve().parents[2]

READ_PROJECT_FILE_TOOL = {
    "type": "function",
    "function": {
        "name": "read_project_file",
        "description": (
            "Read the complete contents of one whitelisted Missu project file. "
            "The path must exactly match one of the allowed paths."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "enum": WHITELIST,
                    "description": "Exact repository-relative file path.",
                },
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
}


def read_project_file(path: str) -> str:
    """Read a file if its exact path is present in WHITELIST."""
    if not isinstance(path, str) or path not in WHITELIST:
        return "Access denied: path is not in the whitelist."

    try:
        file_path = (PROJECT_ROOT / path).resolve(strict=True)
        file_path.relative_to(PROJECT_ROOT)

        if not file_path.is_file():
            return f"Read failed: '{path}' is not a regular file."

        return file_path.read_text(encoding="utf-8")

    except ValueError:
        return f"Access denied: '{path}' resolves outside the project directory."
    except FileNotFoundError:
        return f"Read failed: whitelisted file '{path}' does not exist."
    except (OSError, UnicodeError) as exc:
        return f"Read failed: {type(exc).__name__}: {exc}"


async def request_with_file_tools(
    request_model,
    client,
    model,
    messages,
    timeout,
    attempts,
    max_tool_rounds=5,
):
    """Request a model and process its project-file tool calls."""
    tools = [READ_PROJECT_FILE_TOOL]

    for tool_round in range(max_tool_rounds + 1):
        response = await request_model(
            client,
            model,
            messages,
            timeout,
            attempts,
            tools=tools,
        )

        if response is None or not response.choices:
            return None

        assistant_message = response.choices[0].message
        tool_calls = assistant_message.tool_calls

        if not tool_calls:
            return response

        if tool_round >= max_tool_rounds:
            print(
                f"[AI Help] {model}: maximum tool rounds "
                f"({max_tool_rounds}) exceeded."
            )
            return None

        messages.append(
            assistant_message.model_dump(exclude_none=True)
        )

        for tool_call in tool_calls:
            if tool_call.function.name != "read_project_file":
                result = "Error: unknown tool."
            else:
                try:
                    arguments = json.loads(tool_call.function.arguments)

                    if not isinstance(arguments, dict):
                        result = "Error: invalid tool arguments."
                    else:
                        path = arguments.get("path")
                        result = read_project_file(path)

                except (json.JSONDecodeError, TypeError):
                    result = "Error: invalid tool arguments."

            print(
                f"[AI Help] {model}: "
                f"read_project_file({path!r}) "
                f"-> {len(result)} chars"
            )

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

    return None
