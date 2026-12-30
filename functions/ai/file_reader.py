"""Read-only access to explicitly whitelisted Missu source files."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

from functions.ai.ai_helper import WHITELIST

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
                    "enum": list(WHITELIST),
                    "description": "Exact repository-relative file path.",
                },
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
}


def read_project_file(path: str) -> str:
    """Return a whitelisted project's UTF-8 contents."""
    if not isinstance(path, str) or path not in WHITELIST:
        return "Access denied: path is not in the whitelist."

    file_path = PROJECT_ROOT / path

    try:
        resolved_path = file_path.resolve(strict=True)
        resolved_path.relative_to(PROJECT_ROOT)

        if not resolved_path.is_file():
            return f"Read failed: '{path}' is not a regular file."

        return resolved_path.read_text(encoding="utf-8")

    except ValueError:
        return f"Access denied: '{path}' resolves outside the project directory."
    except FileNotFoundError:
        return f"Read failed: whitelisted file '{path}' does not exist."
    except (OSError, UnicodeError) as exc:
        return f"Read failed: {type(exc).__name__}: {exc}"