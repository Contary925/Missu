import unittest
from types import SimpleNamespace
from unittest.mock import patch

from functions.music.playback_lifecycle import PlaybackLifecycle
from functions.music import session_tracker


class FakeVoiceClient:
    def is_playing(self):
        return True

    def is_paused(self):
        return False


class FakeRepository:
    def __init__(self):
        self.tracks = {}
        self.playbacks = {}
        self.listening = {}
        self.next_id = 1

    def get_track(self, source, source_id):
        return self.tracks.get((source, source_id))

    def create_track(self, **kwargs):
        track = SimpleNamespace(id=self.next_id, **kwargs)
        self.next_id += 1
        self.tracks[(track.source, track.source_id)] = track
        return track

    def create_playback_session(self, **kwargs):
        playback = SimpleNamespace(id=self.next_id, **kwargs, ended_at=None)
        self.next_id += 1
        self.playbacks[playback.id] = playback
        return playback

    def finish_playback_session(self, session_id, ended_at, end_reason):
        playback = self.playbacks[session_id]
        if playback.ended_at is not None:
            return False
        playback.ended_at = ended_at
        playback.end_reason = end_reason
        for session in self.get_active_listening_sessions(session_id):
            self.finish_listening_session(session.id, ended_at)
        return True

    def get_active_listening_sessions(self, playback_session_id):
        return [
            session for session in self.listening.values()
            if session.playback_session_id == playback_session_id
            and session.ended_at is None
        ]

    def create_listening_session(self, **kwargs):
        for session in self.get_active_listening_sessions(kwargs["playback_session_id"]):
            if session.user_id == kwargs["user_id"]:
                return session
        session = SimpleNamespace(
            id=self.next_id,
            **kwargs,
            ended_at=None,
            listened_seconds=0,
        )
        self.next_id += 1
        self.listening[session.id] = session
        return session

    def finish_listening_session(self, session_id, ended_at):
        session = self.listening[session_id]
        if session.ended_at is not None:
            return False
        session.ended_at = ended_at
        session.listened_seconds = max(
            0,
            int((ended_at - session.started_at).total_seconds()),
        )
        return True


class SessionTrackerTests(unittest.TestCase):
    def setUp(self):
        self.lifecycle = PlaybackLifecycle()
        self.repository = FakeRepository()
        self.patcher_lifecycle = patch.object(
            session_tracker,
            "playback_lifecycle",
            self.lifecycle,
        )
        self.patcher_repository = patch.object(
            session_tracker,
            "get_database_repository",
            return_value=self.repository,
        )
        self.patcher_lifecycle.start()
        self.patcher_repository.start()
        self.addCleanup(self.patcher_lifecycle.stop)
        self.addCleanup(self.patcher_repository.stop)

    def test_replacement_preserves_playback_session(self):
        song = {
            "webpage_url": "https://www.youtube.com/watch?v=video-1",
            "title": "Track",
            "duration": 180,
        }
        first = session_tracker.begin_playback_session(1, song, 10)
        second = session_tracker.begin_playback_session(
            1,
            song,
            10,
            preserve_session=True,
        )

        self.assertEqual(first, second)
        self.assertEqual(len(self.repository.playbacks), 1)

    def test_new_track_closes_previous_session_with_skip_reason(self):
        song = {
            "webpage_url": "https://www.youtube.com/watch?v=video-1",
            "title": "Track",
        }
        first = session_tracker.begin_playback_session(1, song, 10)
        self.lifecycle.manual_skips.add(1)

        second = session_tracker.begin_playback_session(
            1,
            {
                "webpage_url": "https://www.youtube.com/watch?v=video-2",
                "title": "Next track",
            },
            10,
        )

        self.assertNotEqual(first, second)
        self.assertEqual(self.repository.playbacks[first].end_reason, "skipped")
        self.assertNotIn(1, self.lifecycle.manual_skips)

    def test_all_humans_in_bot_channel_are_listeners(self):
        playback_id = 42
        self.lifecycle.set_playback_session_id(1, playback_id)
        self.lifecycle.set_state(1, "PLAYING")
        members = [
            SimpleNamespace(id=100, bot=False, self_mute=True, self_deaf=True),
            SimpleNamespace(id=101, bot=False, mute=True, deaf=True, afk=True),
            SimpleNamespace(id=102, bot=True),
        ]
        channel = SimpleNamespace(id=7, members=members)
        guild = SimpleNamespace(id=1, voice_client=FakeVoiceClient())

        session_tracker.reconcile_listeners(
            guild,
            voice_channel=channel,
            explicit_channel=True,
        )

        active = self.repository.get_active_listening_sessions(playback_id)
        self.assertEqual({session.user_id for session in active}, {100, 101})

    def test_voice_outage_closes_listeners_but_keeps_playback(self):
        playback_id = session_tracker.begin_playback_session(
            1,
            {
                "webpage_url": "https://www.youtube.com/watch?v=video-1",
                "title": "Track",
            },
            10,
        )
        self.lifecycle.set_state(1, "PLAYING")
        member = SimpleNamespace(id=100, bot=False)
        channel = SimpleNamespace(id=7, members=[member])
        guild = SimpleNamespace(id=1, voice_client=FakeVoiceClient())

        session_tracker.reconcile_listeners(
            guild,
            voice_channel=channel,
            explicit_channel=True,
        )
        self.assertEqual(
            len(self.repository.get_active_listening_sessions(playback_id)),
            1,
        )

        session_tracker.close_listening_intervals(1)

        self.assertEqual(
            self.repository.get_active_listening_sessions(playback_id),
            [],
        )
        self.assertEqual(
            self.lifecycle.playback_session_id(1),
            playback_id,
        )

    def test_leave_pause_resume_and_bot_disconnect_close_intervals(self):
        playback_id = 42
        self.lifecycle.set_playback_session_id(1, playback_id)
        self.lifecycle.set_state(1, "PLAYING")
        first_member = SimpleNamespace(id=100, bot=False)
        second_member = SimpleNamespace(id=101, bot=False)
        channel = SimpleNamespace(id=7, members=[first_member, second_member])
        guild = SimpleNamespace(id=1, voice_client=FakeVoiceClient())

        session_tracker.reconcile_listeners(
            guild,
            voice_channel=channel,
            explicit_channel=True,
        )
        initial = self.repository.get_active_listening_sessions(playback_id)
        self.assertEqual(len(initial), 2)

        channel.members = [second_member]
        session_tracker.reconcile_listeners(
            guild,
            voice_channel=channel,
            explicit_channel=True,
        )
        active = self.repository.get_active_listening_sessions(playback_id)
        self.assertEqual([session.user_id for session in active], [101])

        self.lifecycle.set_state(1, "PAUSED")
        session_tracker.reconcile_listeners(
            guild,
            voice_channel=channel,
            explicit_channel=True,
        )
        self.assertEqual(
            self.repository.get_active_listening_sessions(playback_id),
            [],
        )

        self.lifecycle.set_state(1, "PLAYING")
        session_tracker.reconcile_listeners(
            guild,
            voice_channel=channel,
            explicit_channel=True,
        )
        self.assertEqual(
            [session.user_id for session in self.repository.get_active_listening_sessions(playback_id)],
            [101],
        )

        session_tracker.reconcile_listeners(
            guild,
            voice_channel=None,
            explicit_channel=True,
        )
        self.assertEqual(
            self.repository.get_active_listening_sessions(playback_id),
            [],
        )


if __name__ == "__main__":
    unittest.main()
