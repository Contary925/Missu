
from dataclasses import dataclass
from datetime import datetime
from typing import Literal


PlaybackEndReason = Literal[
    "finished",
    "skipped",
    "stopped",
    "error",
]


@dataclass(slots=True)
class Track:
    id: int | None
    source: str
    source_id: str
    title: str

    channel_name: str | None
    channel_id: str | None

    duration_seconds: int | None
    thumbnail_url: str | None

    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class PlaybackSession:
    id: int | None
    track_id: int
    guild_id: int
    requester_id: int | None

    started_at: datetime
    ended_at: datetime | None
    end_reason: PlaybackEndReason | None


@dataclass(slots=True)
class ListeningSession:
    id: int | None
    playback_session_id: int
    user_id: int
    voice_channel_id: int

    started_at: datetime
    ended_at: datetime | None
    listened_seconds: int = 0
