import unittest

from functions.call_function import build_legacy_content


class SlashOptionTranslationTests(unittest.TestCase):
    def test_play_options_preserve_legacy_modifier_grammar(self):
        self.assertEqual(
            build_legacy_content(
                "play",
                {
                    "query": "test song",
                    "select": True,
                    "select_limit": 7,
                    "shuffle": True,
                },
            ),
            "test song -select 7 -s",
        )

    def test_play_without_modifiers_preserves_query(self):
        self.assertEqual(
            build_legacy_content("play", {"query": "favlist"}),
            "favlist",
        )

    def test_volume_converts_numeric_option_to_legacy_string(self):
        self.assertEqual(
            build_legacy_content("volume", {"value": 0.75}),
            "0.75",
        )

    def test_ping_preserves_monitor_argument_shape(self):
        self.assertEqual(
            build_legacy_content(
                "ping",
                {
                    "target": "example.com",
                    "success_message": "Website is back",
                },
            ),
            "example.com Website is back",
        )

    def test_commands_without_arguments_receive_empty_content(self):
        self.assertEqual(build_legacy_content("skip", {}), "")


if __name__ == "__main__":
    unittest.main()
