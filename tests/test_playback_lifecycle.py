import unittest
from unittest.mock import patch

from functions.music.playback_lifecycle import PlaybackLifecycle


class FakeGuild:
    def __init__(self, guild_id):
        self.id = guild_id


class FakeVoiceClient:
    def __init__(self, guild_id):
        self.guild = FakeGuild(guild_id)
        self.started = []
        self.stops = 0

    def stop(self):
        self.stops += 1

    def play(self, source, after=None):
        self.started.append((source, after))


class PlaybackLifecycleTests(unittest.TestCase):
    def test_generation_invalidation_rejects_stale_callbacks(self):
        lifecycle = PlaybackLifecycle()
        first = lifecycle.begin_track(10)
        second = lifecycle.invalidate(10)

        self.assertGreater(second, first)
        self.assertFalse(lifecycle.is_current(10, first))
        self.assertTrue(lifecycle.is_current(10, second))

    def test_completion_can_be_claimed_only_once(self):
        lifecycle = PlaybackLifecycle()
        generation = lifecycle.begin_track(10)

        self.assertTrue(lifecycle.claim_completion(10, generation))
        self.assertFalse(lifecycle.claim_completion(10, generation))

        next_generation = lifecycle.begin_track(10)
        self.assertTrue(lifecycle.claim_completion(10, next_generation))

    def test_timing_accounts_for_pause_and_resume(self):
        lifecycle = PlaybackLifecycle()
        with patch(
            "functions.music.playback_lifecycle.time.monotonic",
            side_effect=[100.0, 105.0, 106.0, 120.0, 125.0],
        ):
            lifecycle.begin_track(10, start_offset=10)
            self.assertEqual(lifecycle.position(10), 15)
            lifecycle.pause(10)
            self.assertEqual(lifecycle.position(10), 16)
            lifecycle.resume(10)
            self.assertEqual(lifecycle.position(10), 21)

    def test_source_replacement_invalidates_old_generation(self):
        lifecycle = PlaybackLifecycle()
        voice_client = FakeVoiceClient(10)
        old_generation = lifecycle.begin_track(10)
        lifecycle.start_source(voice_client, object(), None, old_generation)

        new_generation = lifecycle.stop_source(
            voice_client,
            "REPLACING",
            invalidate=True,
        )

        self.assertGreater(new_generation, old_generation)
        self.assertFalse(lifecycle.is_current(10, old_generation))
        self.assertEqual(voice_client.stops, 1)
        self.assertNotIn(10, lifecycle.active_sources)
        self.assertEqual(lifecycle.state(10), "REPLACING")

    def test_source_start_requires_current_generation(self):
        lifecycle = PlaybackLifecycle()
        voice_client = FakeVoiceClient(10)
        generation = lifecycle.begin_track(10)
        lifecycle.invalidate(10)

        self.assertFalse(
            lifecycle.start_source(voice_client, object(), None, generation)
        )
        self.assertEqual(voice_client.started, [])

        current = lifecycle.begin_track(10)
        source = object()
        self.assertTrue(
            lifecycle.start_source(voice_client, source, None, current)
        )
        self.assertEqual(voice_client.started[0][0], source)
        self.assertEqual(lifecycle.state(10), "PLAYING")
        self.assertIs(lifecycle.active_sources[10], source)
        self.assertTrue(lifecycle.claim_completion(10, current))
        self.assertNotIn(10, lifecycle.active_sources)

    def test_session_cleanup_returns_to_idle(self):
        lifecycle = PlaybackLifecycle()
        lifecycle.begin_track(10, 30)
        lifecycle.set_text_channel(10, object())
        lifecycle.set_state(10, "STOPPING")

        lifecycle.clear_session_metadata(10)

        self.assertEqual(lifecycle.state(10), "IDLE")
        self.assertEqual(lifecycle.position(10), 0)
        self.assertIsNone(lifecycle.text_channel(10))


if __name__ == "__main__":
    unittest.main()
