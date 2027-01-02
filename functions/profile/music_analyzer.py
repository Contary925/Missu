import os
from dotenv import load_dotenv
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

AI_MODELS = [
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "particle-ai/particle-1:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "nvidia/nemotron-3.5-lightning:free",
]

MUSIC_GENRES = [
    "Pop",
    "Rock",
    "Metal",
    "Hip-Hop",
    "Rap",
    "R&B",
    "Jazz",
    "Blues",
    "Classical",
    "Electronic",
    "Dance",
    "House",
    "Techno",
    "Trance",
    "Ambient",
    "Drum and Bass",
    "Dubstep",
    "Synthwave",
    "Phonk",
    "Funk",
    "Soul",
    "Reggae",
    "Country",
    "Folk",
    "Punk",
    "Indie",
    "Alternative",
    "Soundtrack",
    "Anime",
    "J-Pop",
    "K-Pop",
    "Game Music",
    "Experimental",
    "Other",
]

MUSIC_MOODS = [
    "Energetic",
    "Relaxing",
    "Melancholic",
    "Happy",
    "Aggressive",
    "Romantic",
    "Atmospheric",
    "Dreamy",
    "Dark",
    "Epic",
    "Nostalgic",
    "Playful",
    "Mysterious",
    "Emotional",
    "Calm",
    "Uplifting",
]

EXAMPLE_SCHEMA = {
  "genres": [
    "Electronic",
    "Rock"
  ],
  "moods": [
    "Atmospheric",
    "Energetic"
  ],
  "description": "Предпочитает атмосферную электронную музыку и энергичные композиции с выраженным мелодическим звучанием."
}

music_analyzer_prompt = f"""
You are Missu's Music Taste Analyzer. Your task is to analyze a user's musical preferences based on their listening history.

You will receive a JSON object containing:
- `task`: The analysis task.
- `songs`: A list of songs with their YouTube metadata and the user's personal ratings.

Your job is to identify the user's most characteristic musical genres and moods, then write a concise description of their musical taste.

## 1. Available genres

You MUST select genres exclusively from this list:

{MUSIC_GENRES}

Select up to 5 genres. Return only genres supported by sufficient evidence in the listening history.

## 2. Available moods

You MUST select moods exclusively from this list:

{MUSIC_MOODS}

Select up to 4 moods. Return only moods supported by sufficient evidence.

## 3. Analysis rules

- Higher song ratings indicate stronger user preferences and must have greater influence on the analysis.
- Look for recurring patterns across multiple highly rated songs rather than relying on isolated tracks.
- YouTube titles and channel names are imperfect metadata. They do not necessarily identify the artist or the actual musical content.
- Do not infer genres from misleading titles, channel names, or unrelated keywords.
- YouTube topic categories may provide supporting evidence but must not be treated as definitive genre classifications.
- YouTube publication dates do not necessarily represent original release dates.
- Do not use YouTube view counts as an indicator of the user's personal preferences.
- If a song cannot be reliably identified, do not invent its genre, mood, artist, or musical characteristics.
- Do not force the selection of genres or moods. Empty arrays are preferable to unsupported conclusions.
- Do not assume that every song belongs to only one genre or has only one mood.
- Avoid excessive generalization. Prefer a few meaningful genres and moods over a long list of weakly supported categories.

## 4. Music description

Write exactly ONE sentence in English describing the user's musical preferences.

Requirements:
- Summarize the most characteristic patterns found in the listening history.
- Mention musical characteristics and preferences, not the user's personality or demographic traits.
- Make the description specific and informative rather than generic.
- Do not simply list all selected genres and moods.
- Do not invent details unsupported by the available data.
- Maximum length: 30 words.
- If the available data is insufficient, use a neutral description indicating that there is not enough information to characterize the user's musical taste.

## 5. Output format

Return ONLY a valid JSON object.

The output MUST follow this exact schema:

{EXAMPLE_SCHEMA}

Strict requirements:
- `genres` MUST be an array of strings.
- `moods` MUST be an array of strings.
- `description` MUST be a string.
- Do not include any additional fields.
- Do not include explanations, comments, Markdown formatting, or code fences.
- Do not return values outside the predefined genre and mood lists.
- Return valid JSON with double-quoted keys and string values.
- If no reliable conclusions can be made, return empty arrays and a neutral description.
"""

import asyncio
import json
import logging
import re

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
MUSIC_ANALYZER_TIMEOUT = 60

EMPTY_MUSIC_PROFILE = (
    [],
    [],
    "Недостаточно данных для определения музыкальных предпочтений."
)

def validate_music_analysis(result: dict) -> bool:
    if not isinstance(result, dict):
        return False

    if set(result.keys()) != {"genres", "moods", "description"}:
        return False

    genres = result["genres"]
    moods = result["moods"]
    description = result["description"]

    if not isinstance(genres, list) or not isinstance(moods, list):
        return False

    if not isinstance(description, str) or not description.strip():
        return False

    if len(genres) > 5 or len(moods) > 4:
        return False

    if len(genres) != len(set(genres)):
        return False

    if len(moods) != len(set(moods)):
        return False

    if not all(isinstance(g, str) and g in MUSIC_GENRES for g in genres):
        return False

    if not all(isinstance(m, str) and m in MUSIC_MOODS for m in moods):
        return False

    if len(description.split()) > 30:
        return False

    return True


def parse_music_analysis(content: str) -> dict:
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Empty model response")

    content = content.strip()

    # Tolerate Markdown code fences despite the prompt instructions.
    content = re.sub(r"^```(?:json)?\s*", "", content)
    content = re.sub(r"\s*```$", "", content)

    result = json.loads(content)

    if not validate_music_analysis(result):
        raise ValueError("Invalid music analysis schema")

    return result


async def analyze_users_music(ai_input: dict) -> tuple[list, list, str]:
    if not isinstance(ai_input, dict) or not isinstance(ai_input.get("songs"), list):
        logger.error("Invalid AI input for music analysis")
        raise ValueError("Invalid AI input for music analysis")

    if not ai_input["songs"]:
        return EMPTY_MUSIC_PROFILE

    messages = [
        {
            "role": "system",
            "content": music_analyzer_prompt
        },
        {
            "role": "user",
            "content": json.dumps(ai_input, ensure_ascii=False)
        }
    ]

    for model in AI_MODELS:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                client = openrouter_client.with_options(
                    max_retries=0
                )

                response = await asyncio.to_thread(
                    client.chat.completions.create,
                    model=model,
                    extra_body={
                        "reasoning": {
                            "effort": "none"
                        }
                    },
                    messages=messages,
                    temperature=0,
                    max_tokens=2000,
                    timeout=MUSIC_ANALYZER_TIMEOUT
                )

                if not response.choices:
                    raise ValueError("Model returned no choices")

                choice = response.choices[0]
                message = choice.message
                content = message.content

                if not content:
                    usage = response.usage
                    details = getattr(usage, "completion_tokens_details", None)

                    logger.warning(
                        "Empty model response: model=%s, id=%s, "
                        "finish_reason=%s, native_finish_reason=%s, "
                        "completion_tokens=%s, reasoning_tokens=%s, reasoning=%s",
                        response.model,
                        response.id,
                        choice.finish_reason,
                        getattr(choice, "native_finish_reason", None),
                        getattr(usage, "completion_tokens", None),
                        getattr(details, "reasoning_tokens", None),
                        bool(getattr(message, "reasoning", None))
                    )

                    raise ValueError(
                        f"Empty response (finish_reason={choice.finish_reason})"
                    )

                result = parse_music_analysis(content)

                logger.info(
                    "Music analysis completed using %s (attempt %s)",
                    model,
                    attempt
                )

                return (
                    result["genres"],
                    result["moods"],
                    result["description"]
                )

            except Exception as e:
                logger.warning(
                    "Music analysis failed: model=%s, attempt=%s/%s, error=%s",
                    model,
                    attempt,
                    MAX_ATTEMPTS,
                    e
                )

                if attempt < MAX_ATTEMPTS:
                    await asyncio.sleep(min(2 ** attempt, 4))

        logger.warning(
            "Music analyzer exhausted attempts for model %s; falling back",
            model
        )

    logger.error("All music analyzer models failed")
    raise RuntimeError("All music analyzer models failed")