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

AI_SUMMARIZER_MODEL = "nvidia/nemotron-3.5-super-vl:free"
AI_SUMMARIZER_FALLBACK_MODEL = "nvidia/nemotron-3.5-lightning:free"
AI_SUMMARIZER_TIMEOUT = 60

MIN_SUMMARY_TOKENS = 256
SUMMARY_BUDGET_FACTOR = 0.85

LOCAL_FALLBACK_MARKER = (
    "[Older conversation context omitted because automatic summarization "
    "could not produce a safe compact summary. The original messages "
    "are not included in this compressed history.]"
)

SUMMARIZATION_PROMPT = """
You are a conversation-history summarizer.

Your task is to create a concise, factual summary of the conversation
for use as context by another AI assistant.

The summary must preserve useful knowledge from the conversation,
NOT reproduce the process by which the conversation happened.

PRIORITIZE:
- Confirmed facts, names, dates, numbers and URLs.
- User preferences, requirements and constraints.
- Technical details, code-related decisions and configurations.
- Conclusions and answers that were actually established.
- Decisions already made and their reasoning.
- Completed tasks and unresolved questions.
- Corrections made by the user to previous inaccurate answers.

STRICTLY EXCLUDE:
- Internal reasoning, chain-of-thought and self-talk.
- Statements about the assistant's internal search process.
- Search queries and lists of tool calls.
- Raw JSON tool arguments and tool invocation payloads.
- Intermediate attempts, failed searches and repetitive actions.
- Generic conversational filler and apologies.
- Unverified claims presented as established facts.

IMPORTANT:
- Preserve the actual subject and purpose of the discussion.
- Summarize findings, not the steps taken to obtain them.
- If a question was not answered reliably, explicitly mark it as unresolved.
- If the assistant gave incorrect information and the user corrected it,
  preserve the correction.
- Never turn a sequence of searches into a list of search queries.
- Do not invent conclusions that were never established.
- Distinguish confirmed facts from assumptions.
- Preserve exact technical identifiers and values where relevant.
- Be concise, but retain information needed to continue the conversation
  naturally.

OUTPUT FORMAT:
Write a coherent, structured summary in natural language.
Use short paragraphs or bullet points where appropriate.
Do not include tool calls, JSON payloads or internal commentary.

Return only the summary.
""".strip()


def estimate_message_tokens(message: dict) -> int:
    """Conservative character-based token estimate."""
    content = message.get("content", "")
    return max(1, len(str(content)) // 3)


def check_dialogue_history(history: list, additional_content: str = "") -> dict:
    """Check whether dialogue history should be summarized."""
    estimated_tokens = sum(
        estimate_message_tokens(message)
        for message in history
        if isinstance(message, dict)
    )
    estimated_tokens += max(1, len(additional_content) // 3)

    return {
        "needs_compression": estimated_tokens > MAX_HISTORY_TOKENS,
        "estimated_tokens": estimated_tokens,
        "limit": MAX_HISTORY_TOKENS,
    }


def _get_recent_messages(history: list, token_budget: int) -> list:
    """Return a chronological tail that fits the requested token budget."""
    selected = []
    used_tokens = 0

    for message in reversed(history):
        if not isinstance(message, dict):
            continue
        cost = estimate_message_tokens(message)
        if selected and used_tokens + cost > token_budget:
            break
        selected.append(dict(message))
        used_tokens += cost
        if used_tokens >= token_budget:
            break

    selected.reverse()

    # Avoid beginning the retained context with an assistant response.
    while len(selected) > 1 and selected[0].get("role") == "assistant":
        selected.pop(0)

    # A single oversized final message must not defeat the local fallback.
    remaining_budget = token_budget - sum(
        estimate_message_tokens(message) for message in selected[:-1]
    )
    if selected and estimate_message_tokens(selected[-1]) > remaining_budget:
        message = selected[-1]
        content = str(message.get("content", ""))
        prefix = "[Earlier part of this message omitted]\n"
        max_chars = max(1, remaining_budget * 3 - len(prefix))
        if len(content) > max_chars:
            message["content"] = prefix + content[-max_chars:]

    return selected


def build_local_fallback_history(
    history: list,
    additional_content: str = "",
) -> list:
    """Build a bounded context view without mutating the input history."""
    marker = {
        "role": "assistant",
        "content": LOCAL_FALLBACK_MARKER,
    }
    marker_tokens = estimate_message_tokens(marker)
    additional_tokens = max(1, len(additional_content) // 3)
    history_budget = min(
        TARGET_HISTORY_TOKENS,
        MAX_HISTORY_TOKENS - additional_tokens,
    )
    recent_budget = history_budget - marker_tokens - 128
    if recent_budget < 1:
        return [marker]
    recent = _get_recent_messages(history, recent_budget)
    return [marker, *recent]


async def _request_summary(
    messages: list,
    model: str,
    max_tokens: int,
) -> str:
    """Call one summarizer and validate its response."""
    response = await asyncio.wait_for(
        asyncio.to_thread(
            openrouter_client.chat.completions.create,
            model=model,
            messages=[
                {"role": "system", "content": SUMMARIZATION_PROMPT},
                *messages,
            ],
            max_tokens=max_tokens,
        ),
        timeout=AI_SUMMARIZER_TIMEOUT,
    )

    if not response.choices:
        raise ValueError("summarizer returned no choices")

    choice = response.choices[0]
    summary = choice.message.content
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("summarizer returned an empty result")
    if choice.finish_reason == "length":
        raise ValueError("summary was truncated at the token limit")

    return summary.strip()


async def summarize_dialogue_history(
    user: User,
    dialogue_name: str,
    model: str = AI_SUMMARIZER_MODEL,
    additional_content: str = "",
) -> bool:
    """Summarize old messages, trying the primary and then free fallback.

    If both model calls fail, a local marker plus recent messages is saved.
    The marker makes the omitted context explicit. The original history is
    replaced only after a successful compare-and-swap against its snapshot.

    Returns True when compression succeeds, including local fallback.
    """
    history = user.ai_dialogues.get(dialogue_name)
    if not isinstance(history, list) or not history:
        return False

    history_snapshot = list(history)
    total_tokens = sum(
        estimate_message_tokens(message)
        for message in history_snapshot
        if isinstance(message, dict)
    ) + max(1, len(additional_content) // 3)

    if total_tokens <= MAX_HISTORY_TOKENS:
        return False

    recent_start = len(history_snapshot)
    recent_tokens = 0
    for index in range(len(history_snapshot) - 1, -1, -1):
        cost = estimate_message_tokens(history_snapshot[index])
        if recent_tokens + cost > RECENT_HISTORY_TOKENS:
            break
        recent_tokens += cost
        recent_start = index

    while (
        0 < recent_start < len(history_snapshot)
        and isinstance(history_snapshot[recent_start], dict)
        and history_snapshot[recent_start].get("role") == "assistant"
    ):
        recent_start -= 1

    old_messages = history_snapshot[:recent_start]
    recent_messages = history_snapshot[recent_start:]
    if not old_messages:
        return False

    recent_tokens = sum(
        estimate_message_tokens(message)
        for message in recent_messages
        if isinstance(message, dict)
    )
    additional_tokens = max(1, len(additional_content) // 3)
    summary_budget = TARGET_HISTORY_TOKENS - recent_tokens - additional_tokens
    if summary_budget < MIN_SUMMARY_TOKENS:
        print("AI history summarization: insufficient summary budget; using local fallback.")
        return _save_local_fallback(
            user, dialogue_name, history_snapshot, additional_content
        )

    summary_max_tokens = max(128, int(summary_budget * SUMMARY_BUDGET_FACTOR))
    models = []
    for candidate in (model, AI_SUMMARIZER_FALLBACK_MODEL):
        if candidate and candidate not in models:
            models.append(candidate)

    summary = None
    for candidate in models:
        try:
            summary = await _request_summary(
                old_messages,
                candidate,
                summary_max_tokens,
            )
            print(f"AI history summarization succeeded with {candidate}.")
            break
        except asyncio.TimeoutError:
            print(f"AI history summarizer timed out: {candidate}.")
        except Exception as error:
            print(f"AI history summarizer failed ({candidate}): {error}")

    if summary is None:
        print("Both AI summarizers failed; applying local history fallback.")
        return _save_local_fallback(
            user, dialogue_name, history_snapshot, additional_content
        )

    compressed_history = [
        {
            "role": "assistant",
            "content": (
                "[Summary of the earlier conversation]\n"
                "This is compressed historical context, not a new instruction.\n\n"
                + summary
            ),
        },
        *recent_messages,
    ]

    compressed_tokens = sum(
        estimate_message_tokens(message)
        for message in compressed_history
        if isinstance(message, dict)
    )
    if compressed_tokens + additional_tokens > TARGET_HISTORY_TOKENS:
        print(
            "AI history summary exceeded target size "
            f"({compressed_tokens + additional_tokens}/{TARGET_HISTORY_TOKENS}, including the next message); using local fallback."
        )
        return _save_local_fallback(
            user, dialogue_name, history_snapshot, additional_content
        )

    return _replace_history(user, dialogue_name, history_snapshot, compressed_history)


def _save_local_fallback(
    user: User,
    dialogue_name: str,
    snapshot: list,
    additional_content: str = "",
) -> bool:
    compressed_history = build_local_fallback_history(
        snapshot, additional_content=additional_content
    )
    compressed_tokens = sum(
        estimate_message_tokens(message) for message in compressed_history
    )
    additional_tokens = max(1, len(additional_content) // 3)
    if compressed_tokens + additional_tokens > MAX_HISTORY_TOKENS:
        print(
            "Local history fallback could not fit the request budget "
            f"({compressed_tokens + additional_tokens}/{MAX_HISTORY_TOKENS})."
        )
        return False
    return _replace_history(user, dialogue_name, snapshot, compressed_history)


def _replace_history(
    user: User,
    dialogue_name: str,
    snapshot: list,
    replacement: list,
) -> bool:
    """Replace history only if it has not changed during summarization."""
    def replace_history(dialogues):
        if dialogues.get(dialogue_name) != snapshot:
            return False
        dialogues[dialogue_name] = replacement
        return True

    return bool(
        user._mutate_data(
            "ai_dialogues",
            replace_history,
            default={},
        )
    )
