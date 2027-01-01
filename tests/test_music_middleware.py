import unittest
from unittest.mock import ANY, AsyncMock, patch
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
            patch("functions.music.music.Guild") as guild_class,
            patch("functions.music.player.PlayerView"),
            patch("functions.music.player.build_player_embed", return_value=object()),
            patch("functions.music.player.register_player_message"),
            patch("functions.music.player.PLAYER_MESSAGES", {}),
        ):
            guild_class.return_value.get_voice_silent.return_value = False
            await now_playing(None, message, "")

        middleware.assert_awaited_once_with(message, force_connection=False)
        channel.send.assert_awaited_once()


    async def test_now_playing_deletes_old_player_and_posts_in_invocation_channel(self):
        guild_id = 987655
        queue = SimpleNamespace(current_song={"title": "Test", "webpage_url": "https://example.com"})
        voice_client = SimpleNamespace(is_playing=lambda: True, is_paused=lambda: False)
        old_message = SimpleNamespace(
            channel=SimpleNamespace(id=111),
            delete=AsyncMock(),
        )
        new_message = SimpleNamespace(id=222)
        channel = SimpleNamespace(id=123, send=AsyncMock(return_value=new_message))
        guild = SimpleNamespace(id=guild_id)
        message = SimpleNamespace(
            author=SimpleNamespace(id=456, voice=None),
            guild=guild,
            channel=channel,
            is_interaction=False,
        )
        player_messages = {guild_id: old_message}

        with (
            patch("functions.music.music.middlewareQueueAction", new=AsyncMock(
                return_value=(queue, voice_client, True)
            )),
            patch("functions.music.music.Guild") as guild_class,
            patch("functions.music.player.PlayerView"),
            patch("functions.music.player.build_player_embed", return_value="embed"),
            patch("functions.music.player.register_player_message") as register,
            patch("functions.music.player.PLAYER_MESSAGES", player_messages),
        ):
            guild_class.return_value.get_voice_silent.return_value = False
            result = await now_playing(None, message, "")

        old_message.delete.assert_awaited_once()
        channel.send.assert_awaited_once_with(embed="embed", view=ANY)
        register.assert_called_once_with(guild_id, new_message, unittest.mock.ANY)
        self.assertIs(result, new_message)

if __name__ == "__main__":
    unittest.main()
