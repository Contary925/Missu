import unittest

from classes.queue import Queue
from functions.music.video_identity import (
    build_youtube_url,
    extract_video_id,
    get_video_id,
    same_video,
)


VIDEO_ID = "dQw4w9WgXcQ"


class VideoIdentityTests(unittest.TestCase):
    def test_extract_video_id_supported_urls(self):
        urls = [
            f"https://www.youtube.com/watch?v={VIDEO_ID}",
            f"https://youtu.be/{VIDEO_ID}",
            f"https://youtube.com/shorts/{VIDEO_ID}",
            f"https://youtube.com/live/{VIDEO_ID}",
            f"https://youtube.com/embed/{VIDEO_ID}",
            f"https://music.youtube.com/watch?v={VIDEO_ID}&list=PL123",
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(extract_video_id(url), VIDEO_ID)

    def test_rejects_non_youtube_and_invalid_ids(self):
        self.assertIsNone(
            extract_video_id("https://example.com/watch?v=" + VIDEO_ID)
        )
        self.assertIsNone(
            extract_video_id("https://youtube.com/watch?v=short")
        )

    def test_build_canonical_url(self):
        self.assertEqual(
            build_youtube_url(VIDEO_ID),
            f"https://www.youtube.com/watch?v={VIDEO_ID}",
        )
        self.assertIsNone(build_youtube_url("invalid"))

    def test_song_identity_ignores_stream_url(self):
        song = {
            "webpage_url": f"https://youtu.be/{VIDEO_ID}",
            "stream_url": "https://cdn.example/audio?token=secret",
        }
        self.assertEqual(get_video_id(song), VIDEO_ID)
        self.assertTrue(same_video(song, build_youtube_url(VIDEO_ID)))

    def test_queue_keeps_song_object_and_removes_by_video_identity(self):
        song = {
            "title": "Track",
            "webpage_url": f"https://youtu.be/{VIDEO_ID}",
            "stream_url": "https://cdn.example/audio",
        }
        queue = Queue()
        queue.add(song)

        self.assertIs(queue.songs[0], song)
        removed = queue.remove_song(build_youtube_url(VIDEO_ID))
        self.assertIs(removed, song)
        self.assertEqual(queue.songs, [])


if __name__ == "__main__":
    unittest.main()
