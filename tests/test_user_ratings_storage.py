import unittest

from classes.user import User


class UserRatingsStorageTests(unittest.TestCase):
    def test_user_does_not_load_legacy_song_ratings_from_private_store(self):
        user = User.__new__(User)
        user.data = {
            "song_ratings": {
                "https://youtube.com/watch?v=legacy": 100,
            }
        }

        user.load()

        self.assertFalse(hasattr(user, "song_ratings"))


if __name__ == "__main__":
    unittest.main()
