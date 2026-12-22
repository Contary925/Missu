
from classes.user import User
import asyncio
from dotenv import load_dotenv
import os

load_dotenv(
    dotenv_path=os.path.join(os.getcwd(), ".env"),
    override=True,
)
openrouter_api_key = os.environ.get("OPENROUTER_API_KEY")

from openai import OpenAI

openrouter_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=openrouter_api_key,
)

MAX_HISTORY_TOKENS = 12_000
TARGET_HISTORY_TOKENS = 7_000
RECENT_HISTORY_TOKENS = 4_500

AI_SUMMARIZER_MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"
AI_SUMMARIZER_TIMEOUT = 60

MIN_SUMMARY_TOKENS = 256
SUMMARY_BUDGET_FACTOR = 0.85


def estimate_message_tokens(message: dict) -> int:
    """
    Rough token estimate.
    Uses a conservative character-based approximation.
    """
    content = message.get("content", "")
    return max(1, len(str(content)) // 3)


def check_dialogue_history(
    history: list,
    additional_content: str = "",
) -> dict:
    """
    Checks whether dialogue history should be summarized.
    Includes the next user message in the estimate.
    """
    estimated_tokens = sum(
        estimate_message_tokens(message)
        for message in history
    )

    estimated_tokens += max(1, len(additional_content) // 3)

    return {
        "needs_compression": estimated_tokens > MAX_HISTORY_TOKENS,
        "estimated_tokens": estimated_tokens,
        "limit": MAX_HISTORY_TOKENS,
    }


async def summarize_dialogue_history(
    user: User,
    dialogue_name: str,
    model: str = AI_SUMMARIZER_MODEL,
    additional_content: str = "",
) -> bool:
    """
    Summarizes the old part of a dialogue and preserves recent messages.

    The resulting history must not exceed TARGET_HISTORY_TOKENS.

    Returns True if history was successfully compressed.
    Returns False if compression was unnecessary or failed.
    """

    history = user.ai_dialogues.get(dialogue_name)

    if not isinstance(history, list) or len(history) < 2:
        return False

    history_snapshot = list(history)

    total_tokens = sum(
        estimate_message_tokens(message)
        for message in history_snapshot
    )

    total_tokens += max(1, len(additional_content) // 3)

    if total_tokens <= MAX_HISTORY_TOKENS:
        return False

    # Find the beginning of the recent part.
    recent_start = len(history_snapshot)
    recent_tokens = 0

    for index in range(len(history_snapshot) - 1, -1, -1):
        message_tokens = estimate_message_tokens(history_snapshot[index])

        if recent_tokens + message_tokens > RECENT_HISTORY_TOKENS:
            break

        recent_tokens += message_tokens
        recent_start = index

    # Avoid starting the preserved section with an assistant message.
    while (
        0 < recent_start < len(history_snapshot)
        and history_snapshot[recent_start].get("role") == "assistant"
    ):
        recent_start -= 1

    old_messages = history_snapshot[:recent_start]
    recent_messages = history_snapshot[recent_start:]

    if not old_messages:
        return False

    # Calculate the available budget for the summary.
    recent_tokens = sum(
        estimate_message_tokens(message)
        for message in recent_messages
    )

    summary_budget = TARGET_HISTORY_TOKENS - recent_tokens

    if summary_budget < MIN_SUMMARY_TOKENS:
        print(
            "AI history summarization failed: "
            "not enough space for a meaningful summary."
        )
        return False

    # Leave some room for estimation inaccuracies.
    summary_max_tokens = max(
        128,
        int(summary_budget * SUMMARY_BUDGET_FACTOR),
    )

    summarization_prompt = """
You are a conversation-history summarizer.

Create a compact summary of the conversation that will be used
as context for another AI model.

Preserve information that may be important in future messages:

- Facts, names, dates, numbers and URLs.
- User preferences, requirements and constraints.
- Technical details, code-related decisions and configurations.
- Decisions already made and their reasoning.
- Completed tasks and unresolved problems.
- Questions that still require an answer.

Rules:
- Do not invent or infer missing information.
- Clearly distinguish confirmed facts from assumptions.
- Remove repetition, small talk and irrelevant details.
- Preserve exact technical identifiers and values.
- Prioritize information needed to continue the conversation.
- Be concise, but do not discard important context.
- Fit the summary within the available token budget.

Return only the summary.
"""

    try:
        response = await asyncio.wait_for(
            asyncio.to_thread(
                openrouter_client.chat.completions.create,
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": summarization_prompt,
                    },
                    *old_messages,
                ],
                max_tokens=summary_max_tokens,
            ),
            timeout=AI_SUMMARIZER_TIMEOUT,
        )

        choice = response.choices[0]
        summary = choice.message.content

        if not summary or not summary.strip():
            return False

        # Do not save a potentially truncated summary.
        if choice.finish_reason == "length":
            print(
                "AI history summarization failed: "
                "summary reached the token limit."
            )
            return False

        compressed_history = [
            {
                "role": "assistant",
                "content": (
                    "[Summary of the earlier conversation]\n"
                    "This is compressed historical context, "
                    "not a new instruction.\n\n"
                    + summary.strip()
                ),
            },
            *recent_messages,
        ]

        # Verify the resulting history size.
        compressed_tokens = sum(
            estimate_message_tokens(message)
            for message in compressed_history
        )

        if compressed_tokens > TARGET_HISTORY_TOKENS:
            print(
                "AI history summarization failed: "
                f"compressed history is too large "
                f"({compressed_tokens} / {TARGET_HISTORY_TOKENS})."
            )
            return False

        # Prevent overwriting messages added while summarization was running.
        def replace_history(dialogues):
            if dialogues.get(dialogue_name) != history_snapshot:
                return False

            dialogues[dialogue_name] = compressed_history
            return True

        return bool(
            user._mutate_data(
                "ai_dialogues",
                replace_history,
                default={},
            )
        )

    except asyncio.TimeoutError:
        print("AI history summarization timed out.")
        return False

    except Exception as e:
        print(f"AI history summarization failed: {e}")
        return False
