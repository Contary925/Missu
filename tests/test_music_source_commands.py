import unittest

from functions.call_function import COMMAND_REGISTRY, build_legacy_content
from functions.music.music import parse_excluded_playlists
from functions.music.recommendations.recommendations import select_recommendations
from classes.user import User


class MusicSourceCommandTests(unittest.TestCase):
    def test_excluded_prefix_syntax_preserves_spaces_and_internal_hyphens(self):
        self.assertEqual(
            parse_excluded_playlists("-playlist1 -playlist three -The score - best songs"),
            ["playlist1", "playlist three", "The score - best songs"],
        )

    def test_excluded_prefix_syntax_ignores_hyphen_followed_by_space(self):
        self.assertEqual(parse_excluded_playlists("- playlist1"), [])

    def test_playlist_name_validation_matches_exclusion_delimiter(self):
        user = object.__new__(User)
        user._mutate_data = lambda key, mutator, default=None: mutator({})
        self.assertFalse(user.playlist_create("Ambiguous -name"))
        self.assertTrue(user.playlist_create("The score - best songs"))

    def test_excluded_slash_syntax_is_comma_separated(self):
        self.assertEqual(
            parse_excluded_playlists("favlist, playlist one"),
            ["favlist", "playlist one"],
        )

    def test_recommendations_exclude_all_supported_saved_url_forms(self):
        saved_urls = [
            "https://music.youtube.com/watch?v=abcdefghijk",
            "https://www.youtube.com/shorts/lmnopqrstuv",
        ]
        candidates = [
            {"videoId": "abcdefghijk", "title": "Already saved"},
            {"videoId": "lmnopqrstuv", "title": "Also saved"},
            {"videoId": "zyxwvutsrqp", "title": "New recommendation"},
        ]
        result = select_recommendations(candidates, {}, seed_urls=saved_urls)
        self.assertEqual(
            [song["webpage_url"] for song in result],
            ["https://www.youtube.com/watch?v=zyxwvutsrqp"],
        )

    def test_play_recommendations_has_no_shuffle_option(self):
        definition = COMMAND_REGISTRY.get("play recommendations")
        self.assertIsNotNone(definition)
        self.assertNotIn("shuffle", [option.name for option in definition.options])
        self.assertIn("playlists", [option.name for option in definition.options])

    def test_play_search_only_exposes_search_specific_options(self):
        definition = COMMAND_REGISTRY.get("play")
        names = [option.name for option in definition.options]
        self.assertIn("select", names)
        self.assertNotIn("temperature", names)

    def test_dedicated_source_options_translate_to_legacy_content(self):
        self.assertEqual(
            build_legacy_content(
                "play recommendations",
                {"playlists": "Rock, favlist"},
            ),
            "Rock, favlist",
        )
        self.assertEqual(
            build_legacy_content(
                "play everything",
                {"excluded": "favlist, Rock"},
            ),
            "favlist, Rock",
        )
        self.assertEqual(build_legacy_content("play random", {}), "")


if __name__ == "__main__":
    unittest.main()
