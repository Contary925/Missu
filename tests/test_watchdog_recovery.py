import unittest
from types import SimpleNamespace
from unittest.mock import patch

import functions.music.music  # Ensure the watchdog's legacy module reference is loaded.
from functions.music import watchdog
from functions.music.playback_lifecycle import playback_lifecycle


class VoiceRecoveryStateTests(unittest.TestCase):
    def setUp(self):
        self.guild_id = 987654
        for mapping in (
            watchdog.voice_recovery_channels,
            watchdog.voice_recovery_offsets,
            watchdog.voice_recovery_paused,
        ):
            mapping.pop(self.guild_id, None)
        playback_lifecycle.set_state(self.guild_id, "PLAYING")
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        for mapping in (
            watchdog.voice_recovery_channels,
            watchdog.voice_recovery_offsets,
            watchdog.voice_recovery_paused,
        ):
            mapping.pop(self.guild_id, None)
        playback_lifecycle.clear_session_metadata(self.guild_id)

    def test_remembers_channel_when_active_voice_client_disappears(self):
        channel = object()
        queue = SimpleNamespace(current_song={"title": "Track"})

        with patch.dict(
            watchdog.functions.music.music.music_queues,
            {self.guild_id: queue},
        ):
            watchdog.remember_voice_channel(
                SimpleNamespace(id=self.guild_id),
                channel,
            )

        self.assertIs(watchdog.voice_recovery_channels[self.guild_id], channel)

    def test_does_not_remember_channel_for_stopped_playback(self):
        channel = object()
        queue = SimpleNamespace(current_song={"title": "Track"})
        playback_lifecycle.set_state(self.guild_id, "STOPPING")

        with patch.dict(
            watchdog.functions.music.music.music_queues,
            {self.guild_id: queue},
        ):
            watchdog.remember_voice_channel(
                SimpleNamespace(id=self.guild_id),
                channel,
            )

        self.assertNotIn(self.guild_id, watchdog.voice_recovery_channels)

    def test_recovery_position_is_frozen_across_retries(self):
        playback_lifecycle.set_state(self.guild_id, "PLAYING")

        with patch(
            "functions.music.player.playback_position",
            return_value=42.5,
        ):
            watchdog.remember_voice_recovery_state(self.guild_id)

        playback_lifecycle.set_state(self.guild_id, "RECOVERING")

        with patch(
            "functions.music.player.playback_position",
            return_value=99.0,
        ):
            watchdog.remember_voice_recovery_state(self.guild_id)

        self.assertEqual(watchdog.voice_recovery_offsets[self.guild_id], 42.5)
        self.assertFalse(watchdog.voice_recovery_paused[self.guild_id])

    def test_recovery_preserves_paused_state(self):
        playback_lifecycle.set_state(self.guild_id, "PAUSED")

        with patch(
            "functions.music.player.playback_position",
            return_value=12.0,
        ):
            watchdog.remember_voice_recovery_state(self.guild_id)

        self.assertTrue(watchdog.voice_recovery_paused[self.guild_id])


if __name__ == "__main__":
    unittest.main()
