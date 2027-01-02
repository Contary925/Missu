import unittest

import sqlcipher3 as sqlite3

from functions.database.repository import DatabaseRepository
from functions.database.schema import apply_migrations


class MusicProfileRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        apply_migrations(self.connection)
        self.repository = DatabaseRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_profile_round_trip_and_automatic_refresh_preserves_manual_time(self):
        self.assertIsNone(self.repository.get_music_profile(42))

        self.repository.save_music_profile(
            42,
            ["Rock"],
            ["Energetic"],
            "A rock-oriented profile.",
            1,
        )
        automatic = self.repository.get_music_profile(42)
        self.assertEqual(automatic["genres"], ["Rock"])
        self.assertIsNone(automatic["last_manual_refresh_at"])

        self.repository.save_music_profile(
            42,
            ["Jazz"],
            ["Calm"],
            "A calm jazz profile.",
            1,
            manual_refresh=True,
        )
        manual = self.repository.get_music_profile(42)
        self.assertIsNotNone(manual["last_manual_refresh_at"])

        self.repository.save_music_profile(
            42,
            ["Metal"],
            ["Dark"],
            "A dark metal profile.",
            1,
            manual_refresh=False,
        )
        refreshed = self.repository.get_music_profile(42)
        self.assertEqual(refreshed["genres"], ["Metal"])
        self.assertEqual(
            refreshed["last_manual_refresh_at"],
            manual["last_manual_refresh_at"],
        )


if __name__ == "__main__":
    unittest.main()
