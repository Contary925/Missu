"""SQLCipher playback/listener session coordination."""

from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

from functions.database.runtime import get_database_repository
from functions.database.models import PlaybackEndReason
from functions.music.playback_lifecycle import playback_lifecycle


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _track_identity(song: dict) -> tuple[str, str]:
    webpage_url = song.get("webpage_url") or ""
    parsed = urlparse(webpage_url)
    host = (parsed.hostname or "").lower()

    if host == "youtu.be":
        video_id = parsed.path.strip("/").split("/", 1)[0]
        return "youtube", song.get("id") or video_id or webpage_url

    if host == "youtube.com" or host.endswith(".youtube.com"):
        video_id = song.get("id") or parse_qs(parsed.query).get("v", [None])[0]
        if not video_id:
            parts = [part for part in parsed.path.split("/") if part]
            if len(parts) >= 2 and parts[0] in {"shorts", "live", "embed"}:
                video_id = parts[1]
        return "youtube", video_id or webpage_url

    return host or "unknown", song.get("id") or webpage_url


def begin_playback_session(
    guild_id: int,
    song: dict,
    requester_id: int | None,
    preserve_session: bool = False,
) -> int | None:
    existing_id = playback_lifecycle.playback_session_id(guild_id)
    if preserve_session and existing_id is not None:
        return existing_id

    if existing_id is not None:
        end_reason = (
            "skipped"
            if guild_id in playback_lifecycle.manual_skips
            else "finished"
        )
        if not finish_playback_session(guild_id, end_reason):
            print(
                f"[STATS] Could not close previous playback session "
                f"{existing_id} in guild {guild_id}; continuing with a new session"
            )
            playback_lifecycle.clear_playback_session_id(guild_id)
        playback_lifecycle.manual_skips.discard(guild_id)

    webpage_url = song.get("webpage_url")
    if not webpage_url:
        print(f"[STATS] Track has no webpage_url; playback will not be recorded")
        return None

    try:
        repository = get_database_repository()
        source, source_id = _track_identity(song)
        track = repository.get_track(source, source_id)
        if track is None:
            duration = song.get("duration")
            duration_seconds = (
                max(0, int(duration))
                if isinstance(duration, (int, float))
                else None
            )
            track = repository.create_track(
                source=source,
                source_id=source_id,
                title=song.get("title", "Unknown"),
                channel_name=song.get("channel") or song.get("uploader"),
                channel_id=song.get("channel_id"),
                duration_seconds=duration_seconds,
                thumbnail_url=song.get("thumbnail"),
            )

        if track is None or track.id is None:
            raise RuntimeError("Track could not be persisted")

        playback = repository.create_playback_session(
            track_id=track.id,
            guild_id=guild_id,
            requester_id=requester_id,
            started_at=_now(),
        )
        if playback is None or playback.id is None:
            raise RuntimeError("Playback session could not be persisted")

        playback_lifecycle.set_playback_session_id(guild_id, playback.id)
        return playback.id

    except Exception as exc:
        print(f"[STATS] Failed to create playback session for guild {guild_id}: {exc}")
        return None


def finish_playback_session(guild_id: int, end_reason: PlaybackEndReason) -> bool:
    session_id = playback_lifecycle.playback_session_id(guild_id)
    if session_id is None:
        return False

    try:
        repository = get_database_repository()
        repository.finish_playback_session(
            session_id=session_id,
            ended_at=_now(),
            end_reason=end_reason,
        )
    except Exception as exc:
        print(
            f"[STATS] Failed to finish playback session {session_id} "
            f"for guild {guild_id}: {exc}"
        )
        return False

    playback_lifecycle.clear_playback_session_id(guild_id)
    return True


def reconcile_listeners(
    guild,
    voice_channel=None,
    explicit_channel: bool = False,
) -> None:
    """Make active listener intervals match the users sharing Missu's channel."""
    guild_id = guild.id
    playback_session_id = playback_lifecycle.playback_session_id(guild_id)
    if playback_session_id is None:
        return

    try:
        repository = get_database_repository()
        channel = voice_channel if explicit_channel else None
        if not explicit_channel:
            voice_client = guild.voice_client
            if voice_client is not None and voice_client.is_connected():
                channel = voice_client.channel

        voice_client = guild.voice_client
        voice_active = voice_client is not None and (
            voice_client.is_playing() or voice_client.is_paused()
        )
        should_listen = (
            playback_lifecycle.state(guild_id) == "PLAYING"
            and channel is not None
            and voice_active
        )
        members = (
            [member for member in channel.members if not member.bot]
            if should_listen
            else []
        )
        desired_users = {member.id for member in members}
        active_sessions = repository.get_active_listening_sessions(
            playback_session_id
        )
        active_by_user = {
            session.user_id: session
            for session in active_sessions
        }

        for session in active_sessions:
            if (
                session.user_id not in desired_users
                or session.voice_channel_id != channel.id
            ):
                repository.finish_listening_session(session.id, _now())

        if not should_listen:
            return

        for member in members:
            existing = active_by_user.get(member.id)
            if existing is not None and existing.voice_channel_id == channel.id:
                continue
            repository.create_listening_session(
                playback_session_id=playback_session_id,
                user_id=member.id,
                voice_channel_id=channel.id,
                started_at=_now(),
            )

    except Exception as exc:
        print(f"[STATS] Failed to reconcile listeners for guild {guild_id}: {exc}")


def close_listening_intervals(guild_id: int) -> None:
    """Close current listener intervals while preserving the playback session."""
    playback_session_id = playback_lifecycle.playback_session_id(guild_id)
    if playback_session_id is None:
        return

    try:
        repository = get_database_repository()
        ended_at = _now()
        for session in repository.get_active_listening_sessions(playback_session_id):
            repository.finish_listening_session(session.id, ended_at)
    except Exception as exc:
        print(
            f"[STATS] Failed to close listener intervals for guild {guild_id}: {exc}"
        )


def close_all_playback_sessions(
    end_reason: PlaybackEndReason = "stopped",
) -> None:
    """Close all sessions still owned by this process during graceful shutdown."""
    for guild_id in list(playback_lifecycle.playback_session_ids):
        finish_playback_session(guild_id, end_reason)
        playback_lifecycle.clear_session_metadata(guild_id)
