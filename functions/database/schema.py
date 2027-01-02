import sqlcipher3 as sqlite3

from collections.abc import Callable


class DatabaseSchemaError(RuntimeError):
    pass


Migration = Callable[[sqlite3.Connection], None]


def create_initial_schema(connection: sqlite3.Connection) -> None:
    statements = (
        """
        CREATE TABLE tracks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            source_id TEXT NOT NULL,
            title TEXT NOT NULL,
            channel_name TEXT,
            channel_id TEXT,
            duration_seconds INTEGER
                CHECK (
                    duration_seconds IS NULL
                    OR duration_seconds >= 0
                ),
            thumbnail_url TEXT,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            UNIQUE (source, source_id)
        )
        """,
        """
        CREATE TABLE playback_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            track_id INTEGER NOT NULL,
            guild_id INTEGER NOT NULL,
            requester_id INTEGER,
            started_at INTEGER NOT NULL,
            ended_at INTEGER,
            end_reason TEXT
                CHECK (
                    end_reason IS NULL
                    OR end_reason IN (
                        'finished', 'skipped', 'stopped', 'error'
                    )
                ),
            CHECK (ended_at IS NULL OR ended_at >= started_at),
            CHECK (
                (ended_at IS NULL AND end_reason IS NULL)
                OR (ended_at IS NOT NULL AND end_reason IS NOT NULL)
            ),
            FOREIGN KEY (track_id)
                REFERENCES tracks(id)
                ON DELETE RESTRICT
        )
        """,
        """
        CREATE TABLE listening_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            playback_session_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            voice_channel_id INTEGER NOT NULL,
            started_at INTEGER NOT NULL,
            ended_at INTEGER,
            listened_seconds INTEGER NOT NULL DEFAULT 0
                CHECK (listened_seconds >= 0),
            CHECK (ended_at IS NULL OR ended_at >= started_at),
            FOREIGN KEY (playback_session_id)
                REFERENCES playback_sessions(id)
                ON DELETE CASCADE
        )
        """,
        """
        CREATE INDEX idx_playback_sessions_track
            ON playback_sessions(track_id, started_at)
        """,
        """
        CREATE INDEX idx_playback_sessions_guild
            ON playback_sessions(guild_id, started_at)
        """,
        """
        CREATE INDEX idx_listening_sessions_user
            ON listening_sessions(user_id, started_at)
        """,
        """
        CREATE INDEX idx_listening_sessions_playback
            ON listening_sessions(playback_session_id)
        """,
    )

    for statement in statements:
        connection.execute(statement)

def add_active_listening_unique_index(
    connection: sqlite3.Connection,
) -> None:
    connection.execute("""
        CREATE UNIQUE INDEX idx_listening_sessions_active_user
        ON listening_sessions(playback_session_id, user_id)
        WHERE ended_at IS NULL
    """)

def add_listening_session_guards(
    connection: sqlite3.Connection,
) -> None:
    connection.execute("""
        CREATE TRIGGER trg_listening_session_validate_insert
        BEFORE INSERT ON listening_sessions
        BEGIN
            SELECT CASE
                WHEN NOT EXISTS (
                    SELECT 1
                    FROM playback_sessions
                    WHERE id = NEW.playback_session_id
                      AND ended_at IS NULL
                      AND started_at <= NEW.started_at
                )
                THEN RAISE(
                    ABORT,
                    'Playback session is not active or started later'
                )
            END;
        END
    """)

    connection.execute("""
        CREATE TRIGGER trg_playback_session_validate_finish
        BEFORE UPDATE OF ended_at ON playback_sessions
        WHEN NEW.ended_at IS NOT NULL
        BEGIN
            SELECT CASE
                WHEN EXISTS (
                    SELECT 1
                    FROM listening_sessions
                    WHERE playback_session_id = NEW.id
                      AND ended_at IS NULL
                      AND started_at > NEW.ended_at
                )
                THEN RAISE(
                    ABORT,
                    'Playback cannot end before active listening session'
                )
            END;
        END
    """)

def add_open_playback_recovery_index(
    connection: sqlite3.Connection,
) -> None:
    connection.execute("""
        CREATE INDEX idx_playback_sessions_open
        ON playback_sessions(started_at)
        WHERE ended_at IS NULL
    """)


def add_music_profiles_table(connection: sqlite3.Connection) -> None:
    connection.execute("""
        CREATE TABLE music_profiles (
            user_id INTEGER PRIMARY KEY,
            genres TEXT NOT NULL,
            moods TEXT NOT NULL,
            description TEXT NOT NULL,
            profile_version INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            last_manual_refresh_at INTEGER
        )
    """)


def add_song_ratings_table(connection: sqlite3.Connection) -> None:
    connection.execute("""
        CREATE TABLE song_ratings (
            user_id INTEGER NOT NULL,
            song_url TEXT NOT NULL,
            rating INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            PRIMARY KEY (user_id, song_url)
        )
    """)
    connection.execute("""
        CREATE INDEX idx_song_ratings_user_rating
        ON song_ratings(user_id, rating DESC)
    """)


# Migration number -> migration function.
MIGRATIONS: dict[int, Migration] = {
    1: create_initial_schema,
    2: add_active_listening_unique_index,
    3: add_listening_session_guards,
    4: add_open_playback_recovery_index,
    5: add_song_ratings_table,
    6: add_music_profiles_table,
}

def get_schema_version(connection: sqlite3.Connection) -> int:
    result = connection.execute(
        "PRAGMA user_version"
    ).fetchone()

    return result[0]


def get_latest_schema_version() -> int:
    return max(MIGRATIONS, default=0)


def validate_migrations() -> None:
    versions = sorted(MIGRATIONS)
    expected = list(range(1, len(versions) + 1))

    if versions != expected:
        raise DatabaseSchemaError(
            "Migration versions must be consecutive and start at 1"
        )


def apply_migrations(connection: sqlite3.Connection) -> int:
    validate_migrations()

    current_version = get_schema_version(connection)
    latest_version = get_latest_schema_version()

    if current_version > latest_version:
        raise DatabaseSchemaError(
            f"Database schema version {current_version} "
            f"is newer than supported version {latest_version}"
        )

    for version in range(current_version + 1, latest_version + 1):
        migration = MIGRATIONS[version]

        try:
            connection.execute("BEGIN IMMEDIATE")
            migration(connection)

            connection.execute(
                f"PRAGMA user_version = {version}"
            )

            connection.commit()

        except Exception as exc:
            connection.rollback()

            raise DatabaseSchemaError(
                f"Failed to apply database migration {version}"
            ) from exc

    return get_schema_version(connection)