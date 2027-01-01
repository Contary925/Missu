import unittest
from types import SimpleNamespace

from functions.music.music import middlewareQueueAction, music_queues


class NonConnectingVoiceMiddlewareTests(unittest.IsolatedAsyncioTestCase):
    async def test_does_not_require_author_voice_when_connection_is_optional(self):
        guild_id = 987653
        music_queues.pop(guild_id, None)
        message = SimpleNamespace(
            author=SimpleNamespace(voice=None),
            guild=SimpleNamespace(id=guild_id, voice_client=None),
            channel=SimpleNamespace(),
        )

        queue, voice_client, ok = await middlewareQueueAction(
            message,
            force_connection=False,
        )

        self.assertTrue(ok)
        self.assertIsNone(voice_client)
        self.assertIsNotNone(queue)
        music_queues.pop(guild_id, None)


if __name__ == "__main__":
    unittest.main()
