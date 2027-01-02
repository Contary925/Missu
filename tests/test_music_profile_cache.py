import unittest
from unittest.mock import AsyncMock, patch

from functions.profile import profile_cache


class RepositoryStub:
    def __init__(self, profile=None):
        self.profile = profile
        self.saved = []
        self.stats_calls = 0

    def get_music_profile(self, user_id):
        return self.profile

    def save_music_profile(
        self, user_id, genres, moods, description, profile_version,
        *, manual_refresh=False,
    ):
        self.saved.append(manual_refresh)
        self.profile = {
            "genres": genres,
            "moods": moods,
            "description": description,
            "profile_version": profile_version,
            "created_at": 1,
            "updated_at": NOW_MS,
            "last_manual_refresh_at": NOW_MS if manual_refresh else (
                self.profile or {}
            ).get("last_manual_refresh_at"),
        }

    def get_user_music_stats(self, user_id, top_limit):
        self.stats_calls += 1
        return {"total_playbacks": self.stats_calls, "top_tracks": []}


NOW_MS = 1_800_000_000_000
CACHED_PROFILE = {
    "genres": ["Rock"],
    "moods": ["Energetic"],
    "description": "A rock-oriented listening profile.",
    "profile_version": profile_cache.PROFILE_VERSION,
    "created_at": NOW_MS - 1000,
    "updated_at": NOW_MS - 1000,
    "last_manual_refresh_at": None,
}


class MusicProfileCacheTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        profile_cache._user_locks.clear()
        self.repository = RepositoryStub(dict(CACHED_PROFILE))
        self.user = type("UserStub", (), {"id": 42})()

    def _patch_repository(self):
        return patch(
            "functions.profile.profile_cache.get_database_repository",
            return_value=self.repository,
        )

    async def test_fresh_cache_skips_generation_but_refreshes_stats(self):
        with (
            self._patch_repository(),
            patch("functions.profile.profile_cache.time.time",
                  return_value=NOW_MS / 1000),
            patch("functions.profile.profile_cache.build_music_profile",
                  new_callable=AsyncMock) as builder,
        ):
            result = await profile_cache.get_music_profile(self.user)

        builder.assert_not_awaited()
        self.assertEqual(result[:3], (
            CACHED_PROFILE["genres"],
            CACHED_PROFILE["moods"],
            CACHED_PROFILE["description"],
        ))
        self.assertEqual(result[3]["total_playbacks"], 1)
        self.assertEqual(result[4], "cached")

    async def test_manual_cooldown_does_not_block_if_no_manual_refresh(self):
        # A recent automatic refresh has no manual timestamp and is presented
        # as already refreshed, rather than as a cooldown rejection.
        self.repository.profile["updated_at"] = NOW_MS
        with (
            self._patch_repository(),
            patch("functions.profile.profile_cache.time.time",
                  return_value=NOW_MS / 1000),
            patch("functions.profile.profile_cache.build_music_profile",
                  new_callable=AsyncMock) as builder,
        ):
            result = await profile_cache.get_music_profile(
                self.user,
                manual_refresh=True,
            )

        builder.assert_not_awaited()
        self.assertEqual(result[4], "already_refreshed")

    async def test_manual_cooldown_returns_cached_profile(self):
        self.repository.profile["last_manual_refresh_at"] = NOW_MS - 30 * 60 * 1000
        self.repository.profile["updated_at"] = NOW_MS - 10 * 60 * 1000
        with (
            self._patch_repository(),
            patch("functions.profile.profile_cache.time.time",
                  return_value=NOW_MS / 1000),
            patch("functions.profile.profile_cache.build_music_profile",
                  new_callable=AsyncMock) as builder,
        ):
            result = await profile_cache.get_music_profile(
                self.user,
                manual_refresh=True,
            )

        builder.assert_not_awaited()
        self.assertEqual(result[4], "cooldown")

    async def test_generation_failure_preserves_stale_profile(self):
        self.repository.profile["updated_at"] = NOW_MS - profile_cache.PROFILE_TTL_MS - 1
        with (
            self._patch_repository(),
            patch("functions.profile.profile_cache.time.time",
                  return_value=NOW_MS / 1000),
            patch(
                "functions.profile.profile_cache.build_music_profile",
                new_callable=AsyncMock,
                side_effect=RuntimeError("provider unavailable"),
            ),
        ):
            result = await profile_cache.get_music_profile(self.user)

        self.assertEqual(result[:3], (
            CACHED_PROFILE["genres"],
            CACHED_PROFILE["moods"],
            CACHED_PROFILE["description"],
        ))
        self.assertEqual(result[4], "stale_fallback")
        self.assertEqual(self.repository.saved, [])

    async def test_automatic_refresh_does_not_set_manual_cooldown(self):
        self.repository.profile["updated_at"] = NOW_MS - profile_cache.PROFILE_TTL_MS - 1
        with (
            self._patch_repository(),
            patch("functions.profile.profile_cache.time.time",
                  return_value=NOW_MS / 1000),
            patch(
                "functions.profile.profile_cache.build_music_profile",
                new_callable=AsyncMock,
                return_value=(["Jazz"], ["Calm"], "A calm jazz profile.", {}),
            ),
        ):
            result = await profile_cache.get_music_profile(self.user)

        self.assertEqual(result[4], "generated")
        self.assertEqual(self.repository.saved, [False])
        self.assertIsNone(self.repository.profile["last_manual_refresh_at"])


if __name__ == "__main__":
    unittest.main()
