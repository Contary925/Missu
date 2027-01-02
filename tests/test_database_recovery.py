import unittest
from datetime import datetime, timedelta, timezone

import sqlcipher3 as sqlite3

from functions.database.repository import DatabaseRepository
from functions.database.schema import apply_migrations


class OrphanedPlaybackRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.executescript(
            """
            CREATE TABLE playback_sessions (
                id INTEGER PRIMARY KEY,
                track_id INTEGER NOT NULL,
                guild_id INTEGER NOT NULL,
                requester_id INTEGER,
                started_at INTEGER NOT NULL,
                ended_at INTEGER,
                end_reason TEXT
            );

            CREATE TABLE listening_sessions (
                id INTEGER PRIMARY KEY,
                playback_session_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                voice_channel_id INTEGER NOT NULL,
                started_at INTEGER NOT NULL,
                ended_at INTEGER,
                listened_seconds INTEGER NOT NULL DEFAULT 0
            );
            """
        )
        self.repository = DatabaseRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    @staticmethod
    def timestamp(value):
        return int(value.timestamp() * 1000)

    def test_recovers_open_playback_and_listener_sessions_atomically(self):
        now = datetime.now(timezone.utc)
        playback_started = now - timedelta(minutes=3)
        listener_started = now - timedelta(minutes=2)

        with self.connection:
            self.connection.execute(
                """
                INSERT INTO playback_sessions
                    (id, track_id, guild_id, requester_id, started_at)
                VALUES (1, 10, 20, 30, ?)
                """,
                (self.timestamp(playback_started),),
            )
            self.connection.execute(
                """
                INSERT INTO listening_sessions
                    (id, playback_session_id, user_id, voice_channel_id, started_at)
                VALUES (1, 1, 40, 50, ?)
                """,
                (self.timestamp(listener_started),),
            )
            self.connection.execute(
                """
                INSERT INTO listening_sessions
                    (id, playback_session_id, user_id, voice_channel_id,
                     started_at, ended_at, listened_seconds)
                VALUES (2, 1, 41, 50, ?, ?, 10)
                """,
                (
                    self.timestamp(listener_started),
                    self.timestamp(now - timedelta(minutes=1)),
                ),
            )
            self.connection.execute(
                """
                INSERT INTO playback_sessions
                    (id, track_id, guild_id, requester_id, started_at,
                     ended_at, end_reason)
                VALUES (2, 11, 20, 30, ?, ?, 'finished')
                """,
                (
                    self.timestamp(playback_started),
                    self.timestamp(now - timedelta(minutes=1)),
                ),
            )

        recovered = self.repository.recover_orphaned_playback_sessions(now)

        self.assertEqual(recovered, (1, 1))
        playback = self.connection.execute(
            "SELECT ended_at, end_reason FROM playback_sessions WHERE id = 1"
        ).fetchone()
        listener = self.connection.execute(
            """
            SELECT ended_at, listened_seconds
            FROM listening_sessions WHERE id = 1
            """
        ).fetchone()
        self.assertEqual(playback, (self.timestamp(now), "error"))
        self.assertEqual(listener[0], self.timestamp(now))
        self.assertEqual(listener[1], 120)

        # A second startup is idempotent.
        self.assertEqual(
            self.repository.recover_orphaned_playback_sessions(now),
            (0, 0),
        )

    def test_schema_v6_keeps_existing_indexes_and_adds_profile_cache(self):
        self.connection.execute("PRAGMA user_version = 3")

        self.assertEqual(apply_migrations(self.connection), 6)

        index_sql = self.connection.execute(
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'index'
                AND name = 'idx_playback_sessions_open'
            """
        ).fetchone()[0]
        self.assertIn("WHERE ended_at IS NULL", index_sql)

        ratings_table = self.connection.execute(
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'table' AND name = 'song_ratings'
            """
        ).fetchone()[0]
        self.assertIn("PRIMARY KEY (user_id, song_url)", ratings_table)

        profiles_table = self.connection.execute(
            """
            SELECT sql
            FROM sqlite_master
            WHERE type = 'table' AND name = 'music_profiles'
            """
        ).fetchone()[0]
        self.assertIn("last_manual_refresh_at", profiles_table)
        self.assertIn("profile_version", profiles_table)

    def test_does_not_close_sessions_started_in_the_future(self):
        now = datetime.now(timezone.utc)
        future = now + timedelta(minutes=1)
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO playback_sessions
                    (id, track_id, guild_id, requester_id, started_at)
                VALUES (1, 10, 20, 30, ?)
                """,
                (self.timestamp(future),),
            )

        self.assertEqual(
            self.repository.recover_orphaned_playback_sessions(now),
            (0, 0),
        )
        row = self.connection.execute(
            "SELECT ended_at FROM playback_sessions WHERE id = 1"
        ).fetchone()
        self.assertIsNone(row[0])


if __name__ == "__main__":
    unittest.main()
