import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from functions.call_function import COMMAND_REGISTRY, build_legacy_content
from functions.music.music import parse_excluded_playlists
from functions.music.recommendations.recommendations import (
    get_recommendations_for_songs,
    select_recommendations,
)
from classes.user import User


class MusicSourceCommandTests(unittest.IsolatedAsyncioTestCase):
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

    async def test_recommendations_exclude_full_library_when_seeds_are_selected(self):
        seed_songs = [
            {"title": "Seed", "webpage_url": "https://youtu.be/abcdefghijk"}
        ]
        library_songs = seed_songs + [
            {"title": "Saved elsewhere", "webpage_url": "https://music.youtube.com/watch?v=lmnopqrstuv"}
        ]
        processing_message = SimpleNamespace(delete=AsyncMock())
        channel = SimpleNamespace(send=AsyncMock(return_value=processing_message))
        message = SimpleNamespace(channel=channel, author=SimpleNamespace(id=123))
        repository = SimpleNamespace(get_song_ratings=Mock(return_value={}))

        with (
            patch("functions.music.recommendations.recommendations.get_database_repository", return_value=repository),
            patch("functions.music.recommendations.recommendations.collect_recommendations", new=AsyncMock(return_value=[])) as collect,
        ):
            await get_recommendations_for_songs(
                seed_songs,
                message,
                no_fallback=True,
                excluded_songs=library_songs,
            )

        excluded_urls = collect.await_args.kwargs["excluded_urls"]
        self.assertEqual(set(excluded_urls), {
            "https://youtu.be/abcdefghijk",
            "https://music.youtube.com/watch?v=lmnopqrstuv",
        })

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
