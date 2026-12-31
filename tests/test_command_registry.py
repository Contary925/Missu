import unittest

from functions.commands import CommandChoice, CommandDefinition, CommandOption, CommandRegistry


async def sample_handler():
    pass


class CommandRegistryTests(unittest.TestCase):
    def test_register_and_get_normalizes_name(self):
        registry = CommandRegistry()
        definition = CommandDefinition(
            name="  Music   Play ",
            handler=sample_handler,
        )

        registry.register(definition)

        self.assertIs(registry.get("music play"), definition)
        self.assertIs(registry.get("MUSIC   PLAY"), definition)

    def test_duplicate_normalized_name_is_rejected(self):
        registry = CommandRegistry()
        registry.register(CommandDefinition("ping", sample_handler))

        with self.assertRaises(ValueError):
            registry.register(CommandDefinition(" PING ", sample_handler))

    def test_from_mapping_preserves_handlers(self):
        registry = CommandRegistry.from_mapping({"ping": sample_handler})

        self.assertEqual(len(registry), 1)
        self.assertIs(registry.get("ping").handler, sample_handler)

    def test_missing_command_returns_none(self):
        self.assertIsNone(CommandRegistry().get("missing"))

    def test_alias_resolves_to_canonical_command(self):
        registry = CommandRegistry.from_mapping(
            {"playlist default": sample_handler},
            {"pld": "playlist default"},
        )

        self.assertEqual(registry.resolve_name("PLD"), "playlist default")
        self.assertIs(registry.resolve("pld").handler, sample_handler)
        self.assertIsNone(registry.get("pld"))

    def test_definition_aliases_are_registered(self):
        registry = CommandRegistry()
        definition = CommandDefinition(
            name="skip",
            handler=sample_handler,
            aliases=("next", "  NEXT "),
        )

        with self.assertRaises(ValueError):
            registry.register(definition)

        self.assertIsNone(registry.get("skip"))

        registry.register(CommandDefinition(
            name="skip",
            handler=sample_handler,
            aliases=("next",),
        ))
        self.assertEqual(registry.resolve_name("next"), "skip")

    def test_metadata_is_attached_to_definitions(self):
        registry = CommandRegistry.from_mapping(
            {"skip": sample_handler},
            metadata={
                "skip": {
                    "description": "Skip the current track.",
                    "guild_only": True,
                }
            },
        )

        definition = registry.get("skip")
        self.assertEqual(definition.description, "Skip the current track.")
        self.assertTrue(definition.guild_only)
        self.assertFalse(definition.slash_enabled)

    def test_defer_policy_is_attached_to_command_definition(self):
        registry = CommandRegistry.from_mapping(
            {"play": sample_handler},
            metadata={"play": {"defer": True}},
        )

        self.assertTrue(registry.get("play").defer)

    def test_metadata_for_unknown_command_is_rejected(self):
        with self.assertRaises(ValueError):
            CommandRegistry.from_mapping(
                {"ping": sample_handler},
                metadata={"missing": {"description": "Unknown"}},
            )

    def test_required_permissions_are_attached_to_definition(self):
        registry = CommandRegistry.from_mapping(
            {"volume": sample_handler},
            metadata={"volume": {"required_permissions": ("manage_guild",)}},
        )

        self.assertEqual(
            registry.get("volume").required_permissions,
            ("manage_guild",),
        )

    def test_command_options_are_attached_to_definition(self):
        option = CommandOption(
            name="query",
            description="Song name or URL",
            option_type="string",
            required=True,
        )
        registry = CommandRegistry.from_mapping(
            {"play": sample_handler},
            metadata={"play": {"options": (option,)}},
        )

        self.assertEqual(registry.get("play").options, (option,))

    def test_command_option_rejects_invalid_choice_configuration(self):
        with self.assertRaises(ValueError):
            CommandOption(
                name="mode",
                description="Playback mode",
                choices=(CommandChoice("Normal", "normal"),),
                autocomplete=True,
            )

    def test_required_options_must_precede_optional_options(self):
        with self.assertRaises(ValueError):
            CommandRegistry.from_mapping(
                {"play": sample_handler},
                metadata={
                    "play": {
                        "options": (
                            CommandOption("query", "Song query", required=False),
                            CommandOption("source", "Source type", required=True),
                        )
                    }
                },
            )

    def test_identity_alias_is_ignored(self):
        registry = CommandRegistry.from_mapping(
            {"deepseek": sample_handler},
            {"deepseek": "deepseek"},
        )

        self.assertEqual(len(registry), 1)
        self.assertIs(registry.resolve("deepseek").handler, sample_handler)

    def test_alias_target_must_exist(self):
        registry = CommandRegistry()

        with self.assertRaises(ValueError):
            registry.register_alias("pld", "playlist default")

    def test_alias_cannot_shadow_command_or_alias(self):
        registry = CommandRegistry.from_mapping(
            {"ping": sample_handler, "skip": sample_handler},
            {"next": "skip"},
        )

        with self.assertRaises(ValueError):
            registry.register_alias("ping", "skip")
        with self.assertRaises(ValueError):
            registry.register_alias("next", "ping")


if __name__ == "__main__":
    unittest.main()
