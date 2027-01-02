
from datetime import datetime, timezone
from functools import wraps
from threading import RLock

import sqlcipher3 as sqlite3

from functions.database.models import (
    ListeningSession,
    PlaybackEndReason,
    PlaybackSession,
    Track,
)


class DatabaseRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection
        self.synchronization_lock = RLock()

    @staticmethod
    def _to_timestamp(value: datetime) -> int:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Datetime must be timezone-aware")

        return int(value.timestamp() * 1000)


    @staticmethod
    def _from_timestamp(value: int | None) -> datetime | None:
        if value is None:
            return None

        return datetime.fromtimestamp(
            value / 1000,
            tz=timezone.utc,
        )

    @classmethod
    def _track_from_row(cls, row: tuple) -> Track:
        return Track(
            id=row[0],
            source=row[1],
            source_id=row[2],
            title=row[3],
            channel_name=row[4],
            channel_id=row[5],
            duration_seconds=row[6],
            thumbnail_url=row[7],
            created_at=cls._from_timestamp(row[8]),
            updated_at=cls._from_timestamp(row[9]),
        )

    @classmethod
    def _playback_from_row(cls, row: tuple) -> PlaybackSession:
        return PlaybackSession(
            id=row[0],
            track_id=row[1],
            guild_id=row[2],
            requester_id=row[3],
            started_at=cls._from_timestamp(row[4]),
            ended_at=cls._from_timestamp(row[5]),
            end_reason=row[6],
        )

    @classmethod
    def _listening_from_row(cls, row: tuple) -> ListeningSession:
        return ListeningSession(
            id=row[0],
            playback_session_id=row[1],
            user_id=row[2],
            voice_channel_id=row[3],
            started_at=cls._from_timestamp(row[4]),
            ended_at=cls._from_timestamp(row[5]),
            listened_seconds=row[6],
        )

    def get_track(self, source: str, source_id: str) -> Track | None:
        row = self.connection.execute(
            """
            SELECT *
            FROM tracks
            WHERE source = ? AND source_id = ?
            """,
            (source, source_id),
        ).fetchone()

        return self._track_from_row(row) if row else None

    def create_track(
        self,
        source: str,
        source_id: str,
        title: str,
        channel_name: str | None = None,
        channel_id: str | None = None,
        duration_seconds: int | None = None,
        thumbnail_url: str | None = None,
    ) -> Track:
        now = self._to_timestamp(datetime.now(timezone.utc))

        with self.connection:
            cursor = self.connection.execute(
                """
                INSERT INTO tracks (
                    source,
                    source_id,
                    title,
                    channel_name,
                    channel_id,
                    duration_seconds,
                    thumbnail_url,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source,
                    source_id,
                    title,
                    channel_name,
                    channel_id,
                    duration_seconds,
                    thumbnail_url,
                    now,
                    now,
                ),
            )

        return self.get_track(source, source_id)

    def create_playback_session(
        self,
        track_id: int,
        guild_id: int,
        requester_id: int | None,
        started_at: datetime,
    ) -> PlaybackSession:
        timestamp = self._to_timestamp(started_at)

        with self.connection:
            cursor = self.connection.execute(
                """
                INSERT INTO playback_sessions (
                    track_id,
                    guild_id,
                    requester_id,
                    started_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (track_id, guild_id, requester_id, timestamp),
            )

            session_id = cursor.lastrowid

        return self.get_playback_session(session_id)

    def get_playback_session(
        self,
        session_id: int,
    ) -> PlaybackSession | None:
        row = self.connection.execute(
            """
            SELECT *
            FROM playback_sessions
            WHERE id = ?
            """,
            (session_id,),
        ).fetchone()

        return self._playback_from_row(row) if row else None

    def recover_orphaned_playback_sessions(
        self,
        ended_at: datetime,
    ) -> tuple[int, int]:
        """Close sessions left open by a previous, unclean process exit."""
        timestamp = self._to_timestamp(ended_at)
        recovered_playbacks = 0
        recovered_listeners = 0

        with self.connection:
            rows = self.connection.execute(
                """
                SELECT id
                FROM playback_sessions
                WHERE ended_at IS NULL
                    AND started_at <= ?
                """,
                (timestamp,),
            ).fetchall()

            for (session_id,) in rows:
                cursor = self.connection.execute(
                    """
                    UPDATE playback_sessions
                    SET ended_at = ?, end_reason = 'error'
                    WHERE id = ?
                        AND ended_at IS NULL
                        AND started_at <= ?
                    """,
                    (timestamp, session_id, timestamp),
                )
                if cursor.rowcount == 0:
                    continue

                recovered_playbacks += 1
                listener_cursor = self.connection.execute(
                    """
                    UPDATE listening_sessions
                    SET
                        ended_at = ?,
                        listened_seconds = MAX(0, (? - started_at) / 1000)
                    WHERE playback_session_id = ?
                        AND ended_at IS NULL
                    """,
                    (timestamp, timestamp, session_id),
                )
                recovered_listeners += max(0, listener_cursor.rowcount)

        return recovered_playbacks, recovered_listeners

    def finish_playback_session(
        self,
        session_id: int,
        ended_at: datetime,
        end_reason: PlaybackEndReason,
    ) -> bool:
        timestamp = self._to_timestamp(ended_at)

        with self.connection:
            cursor = self.connection.execute(
                """
                UPDATE playback_sessions
                SET ended_at = ?, end_reason = ?
                WHERE id = ?
                    AND ended_at IS NULL
                    AND started_at <= ?
                """,
                (timestamp, end_reason, session_id, timestamp),
            )

            if cursor.rowcount == 0:
                return False

            self.connection.execute(
                """
                UPDATE listening_sessions
                SET
                    ended_at = ?,
                    listened_seconds = (? - started_at) / 1000
                WHERE playback_session_id = ?
                    AND ended_at IS NULL
                    AND started_at <= ?
                """,
                (timestamp, timestamp, session_id, timestamp),
            )

        return True

    def create_listening_session(
        self,
        playback_session_id: int,
        user_id: int,
        voice_channel_id: int,
        started_at: datetime,
    ) -> ListeningSession:
        timestamp = self._to_timestamp(started_at)

        with self.connection:
            row = self.connection.execute(
                """
                SELECT *
                FROM listening_sessions
                WHERE playback_session_id = ?
                    AND user_id = ?
                    AND ended_at IS NULL
                """,
                (playback_session_id, user_id),
            ).fetchone()

            if row:
                return self._listening_from_row(row)

            playback = self.connection.execute(
                """
                SELECT ended_at
                FROM playback_sessions
                WHERE id = ?
                """,
                (playback_session_id,),
            ).fetchone()

            if playback is None:
                raise ValueError("Playback session does not exist")

            if playback[0] is not None:
                raise ValueError("Playback session has already ended")

            cursor = self.connection.execute(
                """
                INSERT INTO listening_sessions (
                    playback_session_id,
                    user_id,
                    voice_channel_id,
                    started_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    playback_session_id,
                    user_id,
                    voice_channel_id,
                    timestamp,
                ),
            )

            session_id = cursor.lastrowid

        return self.get_listening_session(session_id)

    def get_listening_session(
        self,
        session_id: int,
    ) -> ListeningSession | None:
        row = self.connection.execute(
            """
            SELECT *
            FROM listening_sessions
            WHERE id = ?
            """,
            (session_id,),
        ).fetchone()

        return self._listening_from_row(row) if row else None

    def finish_listening_session(
        self,
        session_id: int,
        ended_at: datetime,
    ) -> bool:
        timestamp = self._to_timestamp(ended_at)
        
        session = self.get_listening_session(session_id)

        if session is None:
            return False

        if timestamp < self._to_timestamp(session.started_at):
            raise ValueError("Listening session cannot end before it started")

        with self.connection:
            cursor = self.connection.execute(
                """
                UPDATE listening_sessions
                SET
                    ended_at = ?,
                    listened_seconds = (? - started_at) / 1000
                WHERE id = ?
                    AND ended_at IS NULL
                    AND started_at <= ?
                """,
                (timestamp, timestamp, session_id, timestamp),
            )

        return cursor.rowcount > 0


    def get_user_music_stats(
        self,
        user_id: int,
        now: datetime | None = None,
        top_limit: int = 5,
    ) -> dict:
        """Return listening statistics for one user, including active intervals."""
        if top_limit < 1:
            raise ValueError("top_limit must be positive")

        now = now or datetime.now(timezone.utc)
        timestamp = self._to_timestamp(now)

        totals = self.connection.execute(
            """
            SELECT
                COALESCE(SUM(
                    CASE
                        WHEN ls.ended_at IS NOT NULL
                            THEN ls.listened_seconds
                        ELSE MAX(0, (? - ls.started_at) / 1000)
                    END
                ), 0) AS total_listening_seconds,
                COUNT(DISTINCT ls.playback_session_id) AS total_playbacks,
                COUNT(DISTINCT ps.track_id) AS unique_tracks
            FROM listening_sessions ls
            JOIN playback_sessions ps
                ON ps.id = ls.playback_session_id
            WHERE ls.user_id = ?
            """,
            (timestamp, user_id),
        ).fetchone()

        top_rows = self.connection.execute(
            """
            SELECT
                t.id,
                t.title,
                t.channel_name,
                COUNT(DISTINCT ps.id) AS playbacks,
                COALESCE(SUM(
                    CASE
                        WHEN ls.ended_at IS NOT NULL
                            THEN ls.listened_seconds
                        ELSE MAX(0, (? - ls.started_at) / 1000)
                    END
                ), 0) AS listened_seconds
            FROM listening_sessions ls
            JOIN playback_sessions ps
                ON ps.id = ls.playback_session_id
            JOIN tracks t
                ON t.id = ps.track_id
            WHERE ls.user_id = ?
            GROUP BY t.id
            ORDER BY listened_seconds DESC, playbacks DESC, t.title COLLATE NOCASE
            LIMIT ?
            """,
            (timestamp, user_id, top_limit),
        ).fetchall()

        return {
            "total_listening_seconds": int(totals[0] or 0),
            "total_playbacks": int(totals[1] or 0),
            "unique_tracks": int(totals[2] or 0),
            "top_tracks": [
                {
                    "track_id": row[0],
                    "title": row[1],
                    "channel_name": row[2],
                    "playbacks": row[3],
                    "listened_seconds": row[4],
                }
                for row in top_rows
            ],
        }

    def get_music_profile(self, user_id: int) -> dict | None:
        import json
        row = self.connection.execute(
            """
            SELECT genres, moods, description, profile_version,
                   created_at, updated_at, last_manual_refresh_at
            FROM music_profiles
            WHERE user_id = ?
            """,
            (int(user_id),),
        ).fetchone()
        if row is None:
            return None
        return {
            "genres": json.loads(row[0]),
            "moods": json.loads(row[1]),
            "description": row[2],
            "profile_version": row[3],
            "created_at": row[4],
            "updated_at": row[5],
            "last_manual_refresh_at": row[6],
        }

    def save_music_profile(
        self,
        user_id: int,
        genres: list,
        moods: list,
        description: str,
        profile_version: int,
        *,
        manual_refresh: bool = False,
    ) -> None:
        import json
        now = self._to_timestamp(datetime.now(timezone.utc))
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO music_profiles (
                    user_id, genres, moods, description, profile_version,
                    created_at, updated_at, last_manual_refresh_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    genres = excluded.genres,
                    moods = excluded.moods,
                    description = excluded.description,
                    profile_version = excluded.profile_version,
                    updated_at = excluded.updated_at,
                    last_manual_refresh_at = CASE
                        WHEN ? THEN excluded.updated_at
                        ELSE music_profiles.last_manual_refresh_at
                    END
                """,
                (
                    int(user_id),
                    json.dumps(genres, ensure_ascii=False),
                    json.dumps(moods, ensure_ascii=False),
                    description,
                    int(profile_version),
                    now,
                    now,
                    now if manual_refresh else None,
                    int(manual_refresh),
                ),
            )

    def get_active_listening_session(
        self,
        playback_session_id: int,
        user_id: int,
    ) -> ListeningSession | None:
        row = self.connection.execute(
            """
            SELECT *
            FROM listening_sessions
            WHERE playback_session_id = ?
                AND user_id = ?
                AND ended_at IS NULL
            """,
            (playback_session_id, user_id),
        ).fetchone()

        return self._listening_from_row(row) if row else None


    def get_active_listening_sessions(
        self,
        playback_session_id: int,
    ) -> list[ListeningSession]:
        rows = self.connection.execute(
            """
            SELECT *
            FROM listening_sessions
            WHERE playback_session_id = ?
                AND ended_at IS NULL
            ORDER BY id
            """,
            (playback_session_id,),
        ).fetchall()

        return [
            self._listening_from_row(row)
            for row in rows
        ]

    def get_song_ratings(self, user_id, song_urls=None) -> dict[str, int]:
        if song_urls is not None and not song_urls:
            return {}
        parameters = [int(user_id)]
        query = """
            SELECT song_url, rating FROM song_ratings WHERE user_id = ?
        """
        if song_urls is not None:
            query += " AND song_url IN (" + ", ".join("?" for _ in song_urls) + ")"
            parameters.extend(song_urls)
        rows = self.connection.execute(query, parameters).fetchall()
        return {url: rating for url, rating in rows}

    def add_song_rating(self, user_id, song_url: str, value: int) -> int:
        if not isinstance(song_url, str) or not song_url:
            raise ValueError("Song URL must be a non-empty string")
        if type(value) is not int:
            raise TypeError("Rating delta must be an integer")
        now = self._to_timestamp(datetime.now(timezone.utc))
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO song_ratings (user_id, song_url, rating, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, song_url) DO UPDATE SET
                    rating = song_ratings.rating + excluded.rating,
                    updated_at = excluded.updated_at
                """,
                (int(user_id), song_url, value, now),
            )
            row = self.connection.execute(
                "SELECT rating FROM song_ratings WHERE user_id = ? AND song_url = ?",
                (int(user_id), song_url),
            ).fetchone()
        return row[0]



def _synchronized(method):
    """Serialize repository access with database snapshot/checkpoint work."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with self.synchronization_lock:
            return method(self, *args, **kwargs)
    return wrapped


# Every public repository operation must participate in the same lock.
# RLock permits public methods to call other public methods safely.
for _method_name in (
    "get_track",
    "create_track",
    "create_playback_session",
    "get_playback_session",
    "recover_orphaned_playback_sessions",
    "finish_playback_session",
    "create_listening_session",
    "get_listening_session",
    "finish_listening_session",
    "get_user_music_stats",
    "get_active_listening_session",
    "get_active_listening_sessions",
    "get_song_ratings",
    "add_song_rating",
    "get_music_profile",
    "save_music_profile",
):
    setattr(
        DatabaseRepository,
        _method_name,
        _synchronized(getattr(DatabaseRepository, _method_name)),
    )
