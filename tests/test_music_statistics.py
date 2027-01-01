import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import sqlcipher3 as sqlite3

from functions.database.repository import DatabaseRepository
from functions.database.schema import apply_migrations
from functions.profile.build_music_profile import build_music_profile


class MusicStatisticsRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        apply_migrations(self.connection)
        self.repository = DatabaseRepository(self.connection)
        self.now = datetime.now(timezone.utc)

    def tearDown(self):
        self.connection.close()

    def _add_listening(
        self,
        user_id,
        title,
        started_at,
        listened_seconds=None,
    ):
        track = self.repository.create_track(
            source="youtube",
            source_id=f"track-{title}",
            title=title,
        )
        playback = self.repository.create_playback_session(
            track_id=track.id,
            guild_id=100,
            requester_id=user_id,
            started_at=started_at,
        )
        listening = self.repository.create_listening_session(
            playback_session_id=playback.id,
            user_id=user_id,
            voice_channel_id=200,
            started_at=started_at,
        )
        if listened_seconds is not None:
            self.repository.finish_listening_session(
                listening.id,
                started_at + timedelta(seconds=listened_seconds),
            )
            self.repository.finish_playback_session(
                playback.id,
                started_at + timedelta(seconds=listened_seconds),
                "finished",
            )

    def test_user_stats_include_closed_and_active_intervals(self):
        self._add_listening(
            10,
            "Closed track",
            self.now - timedelta(minutes=10),
            listened_seconds=120,
        )
        self._add_listening(
            10,
            "Active track",
            self.now - timedelta(seconds=60),
        )
        self._add_listening(
            11,
            "Other user's track",
            self.now - timedelta(seconds=30),
        )

        stats = self.repository.get_user_music_stats(
            10,
            now=self.now,
        )

        self.assertEqual(stats["total_listening_seconds"], 180)
        self.assertEqual(stats["total_playbacks"], 2)
        self.assertEqual(stats["unique_tracks"], 2)
        self.assertEqual(
            [track["title"] for track in stats["top_tracks"]],
            ["Closed track", "Active track"],
        )

    def test_empty_user_profile_still_returns_four_values_and_stats(self):
        user = type(
            "UserStub",
            (),
            {
                "id": 10,
                "playlists": {},
                "favlist": {},
                "song_ratings": {},
            },
        )()
        expected_stats = {
            "total_listening_seconds": 3600,
            "total_playbacks": 4,
            "unique_tracks": 3,
            "top_tracks": [],
        }

        repository = type(
            "RepositoryStub",
            (),
            {
                "get_user_music_stats": lambda self, user_id, top_limit: expected_stats,
                "get_song_ratings": lambda self, user_id, song_urls=None: {},
            },
        )()

        with patch(
            "functions.profile.build_music_profile.get_database_repository",
            return_value=repository,
        ):
            result = __import__(
                "asyncio"
            ).run(build_music_profile(user))

        self.assertEqual(len(result), 4)
        self.assertEqual(result[0], [])
        self.assertEqual(result[1], [])
        self.assertIsInstance(result[2], str)
        self.assertEqual(result[3], expected_stats)


if __name__ == "__main__":
    unittest.main()
