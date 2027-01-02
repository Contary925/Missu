import unittest

from classes.user import User


VIDEO_ID = "dQw4w9WgXcQ"


def make_user(playlists=None):
    user = object.__new__(User)
    user.playlists = playlists or {}

    def mutate(key, mutator, default=None):
        if key != "playlists":
            raise AssertionError(f"Unexpected field: {key}")
        return mutator(user.playlists)

    user._mutate_data = mutate
    return user


class PlaylistNameTests(unittest.TestCase):
    def test_reserved_as_is_rejected_case_insensitively(self):
        user = make_user()
        for name in ("Rock as Music", "Rock AS Music", "Rock As Music", "Rock aS Music"):
            with self.subTest(name=name):
                self.assertFalse(user.playlist_create(name))

    def test_reserved_as_is_checked_after_name_normalization(self):
        user = make_user()
        self.assertFalse(user.playlist_create("Rock, as, Music"))

    def test_ordinary_playlist_name_is_created(self):
        user = make_user()
        self.assertTrue(user.playlist_create("Rock Music"))
        self.assertIn("Rock Music", user.playlists)


class PlaylistMergeTests(unittest.TestCase):
    def test_merge_deduplicates_same_youtube_video(self):
        first_url = f"https://www.youtube.com/watch?v={VIDEO_ID}"
        duplicate_url = f"https://youtu.be/{VIDEO_ID}"
        second_id = "M7lc1UVf-VE"
        second_url = f"https://www.youtube.com/watch?v={second_id}"
        user = make_user({
            "First": {first_url: "First title"},
            "Second": {
                duplicate_url: "Duplicate title",
                second_url: "Second title",
            },
        })

        result = user.playlist_merge(["First", "Second"], "Combined")

        self.assertEqual(result, 2)
        self.assertEqual(
            user.playlists["Combined"],
            {
                first_url: "First title",
                second_url: "Second title",
            },
        )

    def test_merge_preserves_sources_by_default(self):
        user = make_user({"First": {}, "Second": {}})

        result = user.playlist_merge(["First", "Second"], "Combined")

        self.assertEqual(result, 0)
        self.assertIn("First", user.playlists)
        self.assertIn("Second", user.playlists)
        self.assertIn("Combined", user.playlists)

    def test_merge_deletes_sources_only_when_requested(self):
        user = make_user({"First": {}, "Second": {}})

        result = user.playlist_merge(["First", "Second"], "Combined", delete_sources=True)

        self.assertEqual(result, 0)
        self.assertNotIn("First", user.playlists)
        self.assertNotIn("Second", user.playlists)
        self.assertIn("Combined", user.playlists)

    def test_merge_can_reuse_source_name_when_deleting_sources(self):
        first_url = f"https://www.youtube.com/watch?v={VIDEO_ID}"
        second_id = "M7lc1UVf-VE"
        second_url = f"https://www.youtube.com/watch?v={second_id}"
        user = make_user({
            "First": {first_url: "First title"},
            "Second": {second_url: "Second title"},
        })

        result = user.playlist_merge(
            ["First", "Second"], "First", delete_sources=True
        )

        self.assertEqual(result, 2)
        self.assertEqual(
            user.playlists,
            {"First": {first_url: "First title", second_url: "Second title"}},
        )

    def test_merge_cannot_reuse_source_name_without_deleting_sources(self):
        user = make_user({"First": {}, "Second": {}})

        result = user.playlist_merge(["First", "Second"], "First")

        self.assertEqual(result, "already_exists")
        self.assertEqual(set(user.playlists), {"First", "Second"})

    def test_merge_rejects_reserved_name(self):
        user = make_user({"First": {}, "Second": {}})
        self.assertEqual(
            user.playlist_merge(["First", "Second"], "Rock AS Music"),
            "invalid_name",
        )

    def test_merge_does_not_overwrite_existing_playlist(self):
        user = make_user({
            "First": {},
            "Second": {},
            "Combined": {"existing": "Existing"},
        })

        result = user.playlist_merge(["First", "Second"], "Combined")

        self.assertEqual(result, "already_exists")
        self.assertEqual(user.playlists["Combined"], {"existing": "Existing"})



class PlaylistRenameTests(unittest.TestCase):
    def test_rename_preserves_playlist_contents(self):
        songs = {"https://youtu.be/dQw4w9WgXcQ": "Track"}
        user = make_user({"Old name": songs})

        result = user.playlist_rename("Old name", "New name")

        self.assertEqual(result, "renamed")
        self.assertEqual(user.playlists, {"New name": songs})

    def test_rename_rejects_missing_source(self):
        user = make_user()

        self.assertEqual(user.playlist_rename("Missing", "New"), "missing_source")

    def test_rename_does_not_overwrite_existing_playlist(self):
        user = make_user({"Old": {"old": "Old"}, "Taken": {"taken": "Taken"}})

        result = user.playlist_rename("Old", "Taken")

        self.assertEqual(result, "already_exists")
        self.assertEqual(set(user.playlists), {"Old", "Taken"})
        self.assertEqual(user.playlists["Taken"], {"taken": "Taken"})

    def test_rename_rejects_reserved_name(self):
        user = make_user({"Old": {}})

        self.assertEqual(user.playlist_rename("Old", "New AS Name"), "invalid_name")

    def test_rename_same_name_is_reported(self):
        user = make_user({"Same": {}})

        self.assertEqual(user.playlist_rename("Same", "Same"), "same_name")


if __name__ == "__main__":
    unittest.main()
