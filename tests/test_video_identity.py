import pytest

from classes.queue import Queue
from functions.music.video_identity import (
    build_youtube_url,
    extract_video_id,
    get_video_id,
    same_video,
)


VIDEO_ID = "dQw4w9WgXcQ"


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.youtube.com/watch?v={VIDEO_ID}",
        f"https://youtu.be/{VIDEO_ID}",
        f"https://youtube.com/shorts/{VIDEO_ID}",
        f"https://youtube.com/live/{VIDEO_ID}",
        f"https://youtube.com/embed/{VIDEO_ID}",
        f"https://music.youtube.com/watch?v={VIDEO_ID}&list=PL123",
    ],
)
def test_extract_video_id_supported_urls(url):
    assert extract_video_id(url) == VIDEO_ID


def test_rejects_non_youtube_and_invalid_ids():
    assert extract_video_id("https://example.com/watch?v=" + VIDEO_ID) is None
    assert extract_video_id("https://youtube.com/watch?v=short") is None


def test_build_canonical_url():
    assert build_youtube_url(VIDEO_ID) == (
        f"https://www.youtube.com/watch?v={VIDEO_ID}"
    )
    assert build_youtube_url("invalid") is None


def test_song_identity_ignores_stream_url():
    song = {
        "webpage_url": f"https://youtu.be/{VIDEO_ID}",
        "stream_url": "https://cdn.example/audio?token=secret",
    }
    assert get_video_id(song) == VIDEO_ID
    assert same_video(song, build_youtube_url(VIDEO_ID))


def test_queue_keeps_song_object_and_removes_by_video_identity():
    song = {
        "title": "Track",
        "webpage_url": f"https://youtu.be/{VIDEO_ID}",
        "stream_url": "https://cdn.example/audio",
    }
    queue = Queue()
    queue.add(song)

    assert queue.songs[0] is song
    removed = queue.remove_song(build_youtube_url(VIDEO_ID))
    assert removed is song
    assert queue.songs == []
