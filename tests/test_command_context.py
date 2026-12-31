import unittest

from functions.commands.context import ExecutionContext, LegacyInteractionMessage


class FakeMessage:
    def __init__(self):
        self.author = object()
        self.guild = object()
        self.channel = FakeChannel()
        self.attachments = []
        self.deleted = False

    async def delete(self):
        self.deleted = True


class FakeChannel:
    def __init__(self):
        self.sent = []

    async def send(self, content=None, **kwargs):
        result = (content, kwargs)
        self.sent.append(result)
        return result


class FakeInteractionResponse:
    def __init__(self):
        self.done = False
        self.sent = []
        self.deferred = []

    def is_done(self):
        return self.done

    async def send_message(self, content=None, **kwargs):
        self.sent.append((content, kwargs))
        self.done = True

    async def defer(self, **kwargs):
        self.deferred.append(kwargs)
        self.done = True


class FakeInteraction:
    def __init__(self):
        self.client = object()
        self.user = object()
        self.created_at = object()
        self.id = 123
        self.guild = object()
        self.channel = FakeChannel()
        self.attachments = []
        self.response = FakeInteractionResponse()
        self.original = object()
        self.followups = []
        self.edits = []
        self.deleted = False

    async def original_response(self):
        return self.original

    async def edit_original_response(self, content=None, **kwargs):
        self.edits.append((content, kwargs))
        return self.original

    async def delete_original_response(self):
        self.deleted = True

    @property
    def followup(self):
        class Followup:
            def __init__(self, parent):
                self.parent = parent

            async def send(self, content=None, **kwargs):
                result = (content, kwargs)
                self.parent.followups.append(result)
                return result

        return Followup(self)


class CommandContextTests(unittest.IsolatedAsyncioTestCase):
    async def test_context_from_message_preserves_legacy_send_behavior(self):
        message = FakeMessage()
        context = ExecutionContext.from_message(object(), message)

        self.assertEqual(context.source, "prefix")
        self.assertIs(context.author, message.author)
        self.assertTrue(context.is_guild_context)
        self.assertEqual(context.options, {})

        result = await context.send("hello", delete_after=3)

        self.assertEqual(result, ("hello", {"delete_after": 3}))
        self.assertEqual(message.channel.sent, [result])
        await context.response.delete()
        self.assertTrue(message.deleted)

    async def test_context_from_interaction_sends_initial_response(self):
        interaction = FakeInteraction()
        context = ExecutionContext.from_interaction(
            interaction, options={"query": "test song"}
        )

        self.assertEqual(context.options, {"query": "test song"})
        result = await context.send("hello", ephemeral=True)

        self.assertIs(result, interaction.original)
        self.assertEqual(
            interaction.response.sent,
            [("hello", {"ephemeral": True})],
        )
        self.assertEqual(interaction.followups, [])

    async def test_interaction_send_after_defer_uses_followup(self):
        interaction = FakeInteraction()
        context = ExecutionContext.from_interaction(interaction)

        await context.defer(thinking=True)
        result = await context.send("finished")

        self.assertEqual(interaction.response.deferred, [{"thinking": True}])
        self.assertEqual(result, ("finished", {}))
        self.assertEqual(interaction.followups, [("finished", {})])

    async def test_interaction_followup_does_not_reuse_initial_response(self):
        interaction = FakeInteraction()
        context = ExecutionContext.from_interaction(interaction)

        result = await context.followup("additional")

        self.assertEqual(result, ("additional", {}))
        self.assertEqual(interaction.followups, [("additional", {})])

    async def test_interaction_edit_and_delete_original_response(self):
        interaction = FakeInteraction()
        context = ExecutionContext.from_interaction(interaction)

        await context.response.edit(content="updated")
        await context.response.delete()

        self.assertEqual(interaction.edits, [("updated", {})])
        self.assertTrue(interaction.deleted)


    async def test_legacy_interaction_message_preserves_handler_interface(self):
        interaction = FakeInteraction()
        message = LegacyInteractionMessage(interaction, content="play test song")

        self.assertIs(message.author, interaction.user)
        self.assertIs(message.guild, interaction.guild)
        self.assertEqual(message.content, "play test song")
        self.assertEqual(message.id, interaction.id)
        self.assertIs(message.created_at, interaction.created_at)

        result = await message.channel.send("queued", ephemeral=True)

        self.assertIs(result, interaction.original)
        self.assertEqual(
            interaction.response.sent,
            [("queued", {"ephemeral": True})],
        )

    async def test_legacy_interaction_message_rejects_reactions_explicitly(self):
        message = LegacyInteractionMessage(FakeInteraction())

        with self.assertRaises(NotImplementedError):
            await message.add_reaction("👍")


if __name__ == "__main__":
    unittest.main()
