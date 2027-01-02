import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import functions.call_function as call_function
from functions.call_function import build_legacy_content
from functions.commands import CommandDefinition


class Handler:
    def __init__(self, callback=None):
        self.callback = callback
        self.calls = []

    async def __call__(self, client, message, content, shuffle=False):
        self.calls.append((client, message, content, shuffle))
        if self.callback is not None:
            await self.callback(client, message, content, shuffle)


class FakeInteractionResponse:
    def __init__(self):
        self.done = False
        self.sent = []
        self.deferred = []

    async def send_message(self, content=None, **kwargs):
        self.sent.append((content, kwargs))
        self.done = True

    async def defer(self, **kwargs):
        self.deferred.append(kwargs)
        self.done = True

    def is_done(self):
        return self.done


class FakeInteraction:
    def __init__(self, guild=True, permissions=None, attachment=None):
        self.client = object()
        self.user = SimpleNamespace(
            id=123,
            guild_permissions=SimpleNamespace(**(permissions or {})),
        )
        self.guild = SimpleNamespace(id=789) if guild else None
        self.channel = object()
        self.created_at = object()
        self.id = 456
        self.response = FakeInteractionResponse()
        self.attachment = attachment
        self.edited = []
        self.original = SimpleNamespace(id=999)
        self.followup = SimpleNamespace(send=AsyncMock(return_value=SimpleNamespace(id=1000)))

    async def edit_original_response(self, **kwargs):
        self.edited.append(kwargs)
        return self.original

    async def original_response(self):
        return self.original


class SlashOptionTranslationTests(unittest.TestCase):
    def test_play_options_translate_only_content_based_options(self):
        # shuffle is passed to the handler as a typed keyword argument;
        # it must not be encoded back into the legacy "-s" content syntax.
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
            "test song -select 7",
        )

    def test_play_without_modifiers_preserves_query(self):
        self.assertEqual(
            build_legacy_content("play", {"query": "favlist"}),
            "favlist",
        )

    def test_profile_refresh_action_translates_to_refresh_content(self):
        self.assertEqual(
            build_legacy_content("profile", {"action": "refresh"}),
            "refresh",
        )
        self.assertEqual(
            build_legacy_content("profile", {"action": "view"}),
            "",
        )

    def test_profile_slash_command_exposes_action_choices(self):
        definition = call_function.COMMAND_REGISTRY.get("profile")
        self.assertIsNotNone(definition)
        self.assertTrue(definition.slash_enabled)
        self.assertTrue(definition.defer)
        self.assertEqual(definition.options[0].name, "action")
        self.assertEqual(
            [choice.value for choice in definition.options[0].choices],
            ["view", "refresh"],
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


class SlashDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def test_dispatch_passes_typed_options_and_legacy_content(self):
        handler = Handler()
        definition = CommandDefinition(name="play", handler=handler)
        interaction = FakeInteraction()

        with (
            patch.object(call_function.COMMAND_REGISTRY, "get", return_value=definition),
            patch.object(call_function, "Guild") as guild_class,
        ):
            guild_class.return_value.get_voice_silent.return_value = False
            result = await call_function.dispatch_interaction(
                interaction,
                "play",
                options={
                    "query": "test song",
                    "shuffle": True,
                    "unknown_option": "ignored",
                },
            )

        self.assertEqual(result, 1)
        self.assertEqual(len(handler.calls), 1)
        client, message, content, shuffle = handler.calls[0]
        self.assertIs(client, interaction.client)
        self.assertEqual(content, "test song")
        self.assertTrue(shuffle)
        self.assertTrue(message.is_interaction)
        self.assertEqual(message.content, "play test song")

    async def test_dispatch_defers_before_calling_handler(self):
        handler = Handler()
        definition = CommandDefinition(name="slow", handler=handler, defer=True)
        interaction = FakeInteraction()

        with patch.object(call_function.COMMAND_REGISTRY, "get", return_value=definition):
            result = await call_function.dispatch_interaction(interaction, "slow")

        self.assertEqual(result, 1)
        self.assertEqual(interaction.response.deferred, [{"thinking": True}])
        self.assertEqual(len(handler.calls), 1)

    async def test_dispatch_rejects_guild_only_command_outside_server(self):
        handler = Handler()
        definition = CommandDefinition(
            name="server-only", handler=handler, guild_only=True
        )
        interaction = FakeInteraction(guild=False)

        with patch.object(call_function.COMMAND_REGISTRY, "get", return_value=definition):
            result = await call_function.dispatch_interaction(interaction, "server-only")

        self.assertEqual(result, 0)
        self.assertEqual(
            interaction.response.sent,
            [("Command only available in servers!", {"ephemeral": True})],
        )
        self.assertEqual(handler.calls, [])

    async def test_dispatch_rejects_missing_permissions(self):
        handler = Handler()
        definition = CommandDefinition(
            name="admin", handler=handler, required_permissions=("manage_guild",)
        )
        interaction = FakeInteraction(permissions={"manage_guild": False})

        with patch.object(call_function.COMMAND_REGISTRY, "get", return_value=definition):
            result = await call_function.dispatch_interaction(interaction, "admin")

        self.assertEqual(result, 0)
        self.assertEqual(
            interaction.response.sent,
            [(
                "You need the Manage Server permission to change server settings.",
                {"ephemeral": True},
            )],
        )
        self.assertEqual(handler.calls, [])

    async def test_dispatch_exposes_attachment_through_message_interface(self):
        attachment = SimpleNamespace(filename="image.png", content_type="image/png")
        handler = Handler()
        definition = CommandDefinition(name="ai", handler=handler)
        interaction = FakeInteraction(attachment=attachment)

        with patch.object(call_function.COMMAND_REGISTRY, "get", return_value=definition):
            result = await call_function.dispatch_interaction(
                interaction, "ai", options={"image": attachment}
            )

        self.assertEqual(result, 1)
        self.assertEqual(handler.calls[0][1].attachments, (attachment,))

    async def test_handler_exception_is_not_silently_swallowed(self):
        async def fail(client, message, content, shuffle=False):
            raise RuntimeError("handler failed")

        handler = Handler(fail)
        definition = CommandDefinition(name="broken", handler=handler)
        interaction = FakeInteraction()

        with patch.object(call_function.COMMAND_REGISTRY, "get", return_value=definition):
            with self.assertRaisesRegex(RuntimeError, "handler failed"):
                await call_function.dispatch_interaction(interaction, "broken")

        self.assertEqual(len(handler.calls), 1)


    async def test_now_playing_is_deferred_and_uses_silent_music_ack_policy(self):
        definition = call_function.COMMAND_REGISTRY.get("now playing")
        self.assertTrue(definition.defer)

        handler = Handler()
        test_definition = CommandDefinition(name="now playing", handler=handler, defer=True)
        interaction = FakeInteraction()
        with (
            patch.object(call_function.COMMAND_REGISTRY, "get", return_value=test_definition),
            patch.object(call_function, "Guild") as guild_class,
        ):
            guild_class.return_value.get_voice_silent.return_value = False
            await call_function.dispatch_interaction(interaction, "now playing")

        self.assertEqual(interaction.response.deferred, [{"thinking": True}])
        self.assertEqual(len(handler.calls), 1)

    async def test_now_playing_stays_public_in_silent_mode(self):
        async def send_player(client, message, content, shuffle=False):
            await message.channel.send(embed="public player")

        handler = Handler(send_player)
        definition = CommandDefinition(name="now playing", handler=handler, defer=True)
        interaction = FakeInteraction()
        with (
            patch.object(call_function.COMMAND_REGISTRY, "get", return_value=definition),
            patch.object(call_function, "Guild") as guild_class,
        ):
            guild_class.return_value.get_voice_silent.return_value = True
            await call_function.dispatch_interaction(interaction, "now playing")

        self.assertEqual(interaction.response.deferred, [{"thinking": True}])
        self.assertEqual(
            interaction.edited,
            [{"content": None, "embed": "public player"}],
        )


    async def test_deferred_handler_send_edits_original_response(self):
        async def send_player(client, message, content, shuffle=False):
            await message.channel.send(embed="player")

        handler = Handler(send_player)
        definition = CommandDefinition(
            name="now playing",
            handler=handler,
            defer=True,
            guild_only=True,
        )
        interaction = FakeInteraction()

        with (
            patch.object(call_function.COMMAND_REGISTRY, "get", return_value=definition),
            patch.object(call_function, "Guild") as guild_class,
        ):
            guild_class.return_value.get_voice_silent.return_value = False
            await call_function.dispatch_interaction(interaction, "now playing")

        self.assertEqual(interaction.response.deferred, [{"thinking": True}])
        self.assertEqual(interaction.edited, [{"content": None, "embed": "player"}])
        interaction.followup.send.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
