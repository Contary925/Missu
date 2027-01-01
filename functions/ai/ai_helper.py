
import json
from pathlib import Path

WHITELIST = [
    # Documentation and public command interface.
    "README.md",
    "functions/help.py",
    "functions/help_ru.py",
    "functions/commands/definitions.py",

    # Command translation and Slash registration.
    "functions/call_function.py",
    "functions/commands/slash.py",
    "functions/commands/registry.py",

    # Music and playback features.
    "functions/music/music.py",
    "functions/music/playlists.py",
    "functions/music/recommendations/recommendations.py",
    "functions/music/find_lyrics.py",
    "functions/music/get_link.py",
    "functions/music/server_voice_settings.py",
    "functions/music/player.py",
    "functions/music/playback_lifecycle.py",
    "functions/music/session_tracker.py",
    "functions/music/watchdog.py",
    "functions/profile/build_profile.py",
    "functions/profile/build_music_profile.py",
    "functions/profile/get_songs_metadata.py",
    "functions/profile/music_analyzer.py",
    "docs/privacy-policy.md",
    "functions/emojis/webhooks.py",
    "classes/queue.py",
    "classes/user.py",
    "classes/guild.py",

    # Other user-facing command handlers.
    "functions/interactions.py",
    "functions/gifs.py",
    "functions/react.py",
    "functions/reply.py",
    "functions/alias.py",
    "functions/full_command_alias.py",
    "functions/emojis/emojis.py",
    "functions/gamba.py",
    "functions/press_F.py",

    # Administrative commands, only when the user asks about them.
    "functions/perms.py",
    "functions/ping.py",
    "functions/shutdown.py",
    "functions/reboot.py",
    "PoS/pos.py",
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
    max_tool_rounds=12,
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
                f"({max_tool_rounds}) reached; requesting a final answer "
                "without more tools."
            )
            messages.append(
                assistant_message.model_dump(exclude_none=True)
            )
            for tool_call in tool_calls:
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": (
                        "The project-file reading budget is exhausted. "
                        "Answer now using the information already collected. "
                        "Do not request more tools; clearly state any uncertainty."
                    ),
                })
            return await request_model(
                client,
                model,
                messages,
                timeout,
                attempts,
                tools=[],
            )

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
