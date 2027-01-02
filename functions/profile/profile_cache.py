"""Persistent cache and refresh policy for generated music profiles."""

import asyncio
import logging
import time

from functions.database.runtime import get_database_repository
from functions.profile.build_music_profile import build_music_profile

logger = logging.getLogger(__name__)

PROFILE_VERSION = 1
PROFILE_TTL_MS = 24 * 60 * 60 * 1000
MANUAL_REFRESH_COOLDOWN_MS = 60 * 60 * 1000
RECENT_AUTO_REFRESH_MS = 2 * 60 * 1000

_user_locks: dict[int, asyncio.Lock] = {}


def _lock_for(user_id: int) -> asyncio.Lock:
    lock = _user_locks.get(user_id)
    if lock is None:
        lock = asyncio.Lock()
        _user_locks[user_id] = lock
    return lock


def _is_fresh(profile: dict, now_ms: int) -> bool:
    return (
        profile["profile_version"] == PROFILE_VERSION
        and now_ms - profile["updated_at"] < PROFILE_TTL_MS
    )


def _profile_tuple(profile: dict) -> tuple[list, list, str]:
    return profile["genres"], profile["moods"], profile["description"]


async def get_music_profile(
    user,
    *,
    manual_refresh: bool = False,
) -> tuple[list, list, str, dict, str]:
    """Return cached/generated profile, fresh stats, and refresh outcome.

    Outcomes: cached, generated, refreshed, cooldown, already_refreshed,
    or stale_fallback.
    """
    repository = get_database_repository()
    user_id = int(user.id)
    lock = _lock_for(user_id)

    async with lock:
        now_ms = int(time.time() * 1000)
        cached = repository.get_music_profile(user_id)

        if cached is not None and manual_refresh:
            last_manual = cached["last_manual_refresh_at"]
            updated_at = cached["updated_at"]

            # A recent automatic generation already fulfilled the user's
            # immediate intent. Return it without starting another LLM call
            # or presenting a misleading cooldown rejection.
            if (
                (last_manual is not None and updated_at > last_manual)
                or (
                    last_manual is None
                    and now_ms - updated_at < RECENT_AUTO_REFRESH_MS
                )
            ):
                outcome = "already_refreshed"
                stats = repository.get_user_music_stats(user_id, top_limit=5)
                genres, moods, description = _profile_tuple(cached)
                return genres, moods, description, stats, outcome

            if (
                last_manual is not None
                and now_ms - last_manual < MANUAL_REFRESH_COOLDOWN_MS
            ):
                outcome = "cooldown"
                stats = repository.get_user_music_stats(user_id, top_limit=5)
                genres, moods, description = _profile_tuple(cached)
                return genres, moods, description, stats, outcome

        if cached is not None and not manual_refresh and _is_fresh(cached, now_ms):
            stats = repository.get_user_music_stats(user_id, top_limit=5)
            genres, moods, description = _profile_tuple(cached)
            return genres, moods, description, stats, "cached"

        try:
            genres, moods, description, _ = await build_music_profile(user)
        except Exception:
            logger.exception("Music profile generation failed for user %s", user_id)
            if cached is None:
                stats = repository.get_user_music_stats(user_id, top_limit=5)
                return (
                    [],
                    [],
                    "Недостаточно данных для определения музыкальных предпочтений.",
                    stats,
                    "stale_fallback",
                )

            stats = repository.get_user_music_stats(user_id, top_limit=5)
            old_genres, old_moods, old_description = _profile_tuple(cached)
            return old_genres, old_moods, old_description, stats, "stale_fallback"

        repository.save_music_profile(
            user_id,
            genres,
            moods,
            description,
            PROFILE_VERSION,
            manual_refresh=manual_refresh,
        )
        stats = repository.get_user_music_stats(user_id, top_limit=5)
        return (
            genres,
            moods,
            description,
            stats,
            "refreshed" if manual_refresh else "generated",
        )
