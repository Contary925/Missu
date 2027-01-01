import unittest

import sqlcipher3 as sqlite3

from functions.database.legacy_migration import migrate_legacy_song_ratings
from functions.database.repository import DatabaseRepository
from functions.database.schema import apply_migrations


class FakeStore:
    def __init__(self, data):
        self.data = data

    def snapshot(self):
        return self.data


class SongRatingsMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        apply_migrations(self.connection)
        self.repository = DatabaseRepository(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_imports_all_users_and_preserves_exact_ratings(self):
        store = FakeStore({
            "discord_users": {
                "1001": {
                    "song_ratings": {
                        "https://youtube.com/watch?v=aaa": 25,
                        "https://youtube.com/watch?v=bbb": -100,
                    }
                },
                "1002": {
                    "song_ratings": {
                        "https://youtube.com/watch?v=ccc": 0,
                    }
                },
                "1003": {"favlist": {}},
            }
        })

        imported = migrate_legacy_song_ratings(store, self.repository)

        self.assertEqual(imported, 3)
        self.assertEqual(
            self.repository.get_song_ratings(1001),
            {
                "https://youtube.com/watch?v=aaa": 25,
                "https://youtube.com/watch?v=bbb": -100,
            },
        )
        self.assertEqual(
            self.repository.get_song_ratings(1002),
            {"https://youtube.com/watch?v=ccc": 0},
        )

    def test_repeated_import_does_not_overwrite_new_sql_ratings(self):
        store = FakeStore({
            "discord_users": {
                "1001": {
                    "song_ratings": {
                        "https://youtube.com/watch?v=aaa": 20,
                    }
                }
            }
        })

        self.assertEqual(
            migrate_legacy_song_ratings(store, self.repository),
            1,
        )
        self.repository.add_song_rating(
            1001,
            "https://youtube.com/watch?v=aaa",
            5,
        )

        self.assertEqual(
            migrate_legacy_song_ratings(store, self.repository),
            0,
        )
        self.assertEqual(
            self.repository.get_song_ratings(1001),
            {"https://youtube.com/watch?v=aaa": 25},
        )

    def test_rating_updates_are_atomic_deltas_and_user_scoped(self):
        self.assertEqual(
            self.repository.add_song_rating(1001, "song-url", 20),
            20,
        )
        self.assertEqual(
            self.repository.add_song_rating(1001, "song-url", -5),
            15,
        )
        self.assertEqual(self.repository.get_song_ratings(1001), {"song-url": 15})
        self.assertEqual(self.repository.get_song_ratings(1002), {})

    def test_invalid_legacy_data_rolls_back_entire_import(self):
        with self.assertRaises(ValueError):
            self.repository.import_legacy_song_ratings({
                "1001": {"valid-url": 10},
                "1002": {"invalid-url": "not-an-integer"},
            })

        self.assertEqual(self.repository.get_song_ratings(1001), {})

    def test_can_filter_ratings_by_song_urls(self):
        self.repository.import_legacy_song_ratings({
            "1001": {"first": 1, "second": 2, "third": 3}
        })

        self.assertEqual(
            self.repository.get_song_ratings(1001, ["second", "third"]),
            {"second": 2, "third": 3},
        )
        self.assertEqual(self.repository.get_song_ratings(1001, []), {})


if __name__ == "__main__":
    unittest.main()
