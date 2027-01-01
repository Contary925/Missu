import unittest
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace

from functions.music.music import middlewareQueueAction, music_queues, now_playing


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


    async def test_now_playing_reads_existing_connection_without_reconnecting(self):
        guild_id = 987654
        queue = SimpleNamespace(current_song={"title": "Test", "webpage_url": "https://example.com"})
        voice_client = SimpleNamespace(is_playing=lambda: True, is_paused=lambda: False)
        channel = SimpleNamespace(id=123, send=AsyncMock(return_value=object()))
        guild = SimpleNamespace(id=guild_id)
        message = SimpleNamespace(
            author=SimpleNamespace(id=456, voice=None),
            guild=guild,
            channel=channel,
            is_interaction=False,
        )

        with (
            patch("functions.music.music.middlewareQueueAction", new=AsyncMock(
                return_value=(queue, voice_client, True)
            )) as middleware,
            patch("classes.guild.Guild.get_voice_silent", return_value=False),
            patch("functions.music.player.PlayerView"),
            patch("functions.music.player.build_player_embed", return_value=object()),
            patch("functions.music.player.register_player_message"),
            patch("functions.music.player.PLAYER_MESSAGES", {}),
        ):
            await now_playing(None, message, "")

        middleware.assert_awaited_once_with(message, force_connection=False)
        channel.send.assert_awaited_once()

if __name__ == "__main__":
    unittest.main()
