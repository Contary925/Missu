"""Helpers for identifying YouTube videos independently of stream URLs."""
import re
from urllib.parse import parse_qs, urlparse

_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "www.youtu.be",
}


def extract_video_id(url: str | None) -> str | None:
    """Extract an 11-character YouTube video ID from a supported URL."""
    if not isinstance(url, str) or not url.strip():
        return None
    candidate = url.strip()
    if not candidate.startswith(("http://", "https://")):
        candidate = "https://" + candidate
    try:
        parsed = urlparse(candidate)
    except ValueError:
        return None
    host = (parsed.hostname or "").lower()
    if host not in _YOUTUBE_HOSTS:
        return None

    video_id = None
    if host in {"youtu.be", "www.youtu.be"}:
        video_id = parsed.path.strip("/").split("/", 1)[0]
    elif parsed.path == "/watch":
        video_id = parse_qs(parsed.query).get("v", [None])[0]
    else:
        parts = [part for part in parsed.path.split("/") if part]
        if len(parts) >= 2 and parts[0] in {"shorts", "live", "embed", "v"}:
            video_id = parts[1]

    return video_id if isinstance(video_id, str) and _VIDEO_ID_RE.fullmatch(video_id) else None


def build_youtube_url(video_id: str | None) -> str | None:
    """Build the canonical watch URL for a valid YouTube video ID."""
    if not isinstance(video_id, str) or not _VIDEO_ID_RE.fullmatch(video_id):
        return None
    return f"https://www.youtube.com/watch?v={video_id}"


def get_video_id(value) -> str | None:
    """Accept a YouTube URL or a song mapping; never inspect stream_url."""
    if isinstance(value, str):
        return extract_video_id(value)
    if isinstance(value, dict):
        for key in ("webpage_url", "original_url"):
            video_id = extract_video_id(value.get(key))
            if video_id:
                return video_id
        video_id = value.get("id")
        if isinstance(video_id, str) and _VIDEO_ID_RE.fullmatch(video_id):
            return video_id
    return None


def same_video(left, right) -> bool:
    """Return whether two URLs/song mappings identify the same video."""
    left_id = get_video_id(left)
    return left_id is not None and left_id == get_video_id(right)
