import unittest

from functions.commands import CommandDefinition, CommandRegistry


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


if __name__ == "__main__":
    unittest.main()
