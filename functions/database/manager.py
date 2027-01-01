
import os
import re
import sqlcipher3 as sqlite3

from pathlib import Path

from functions.database.schema import apply_migrations

class DatabaseError(RuntimeError):
    pass


class DatabaseManager:
    def __init__(
        self,
        db_path: str | Path = "data/missu.db",
    ):
        self.db_path = Path(db_path)
        self._connection: sqlite3.Connection | None = None

    def initialize(self) -> None:
        if self._connection is not None:
            return

        key = os.environ.get("DATABASE_KEY")
        if not key:
            raise DatabaseError("DATABASE_KEY is not configured")

        if not re.fullmatch(r"[0-9a-fA-F]{64}", key):
            raise DatabaseError(
                "DATABASE_KEY must contain exactly 64 hexadecimal characters"
            )

        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        connection = None

        try:
            connection = sqlite3.connect(
                self.db_path,
                check_same_thread=False,
            )

            # The key is validated hexadecimal data, not arbitrary SQL input.
            connection.execute(f"PRAGMA key = \"x'{key}'\"")


            cipher_version = connection.execute(
                "PRAGMA cipher_version"
            ).fetchone()

            if not cipher_version or not cipher_version[0]:
                raise DatabaseError("SQLCipher is not available")

            # Force database access to verify the encryption key.
            connection.execute(
                "SELECT count(*) FROM sqlite_master"
            ).fetchone()
            
            connection.execute("PRAGMA foreign_keys = ON")

            apply_migrations(connection)

            
            connection.execute("PRAGMA busy_timeout = 5000")
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA cipher_memory_security = ON")

            self._connection = connection
            connection = None

        except DatabaseError:
            raise

        except sqlite3.DatabaseError as exc:
            raise DatabaseError(
                "Database initialization failed. "
                "Check the encryption key and database integrity."
            ) from exc

        except OSError as exc:
            raise DatabaseError(
                "Cannot access database file"
            ) from exc

        finally:
            if connection is not None:
                connection.close()

    @property
    def connection(self) -> sqlite3.Connection:
        if self._connection is None:
            raise DatabaseError(
                "Database has not been initialized"
            )

        return self._connection

    def checkpoint_for_sync(self) -> tuple[int, int, int]:
        """Flush all committed WAL pages into the main database file."""
        connection = self.connection
        try:
            result = connection.execute(
                "PRAGMA wal_checkpoint(TRUNCATE)"
            ).fetchone()
        except sqlite3.DatabaseError as exc:
            raise DatabaseError(
                "Could not checkpoint SQLCipher WAL before Git synchronization"
            ) from exc

        if result is None or len(result) != 3:
            raise DatabaseError("SQLCipher returned an invalid WAL checkpoint result")

        busy, log_frames, checkpointed_frames = map(int, result)
        if busy != 0 or log_frames != 0:
            raise DatabaseError(
                "SQLCipher WAL checkpoint was incomplete "
                f"(busy={busy}, log_frames={log_frames}, "
                f"checkpointed_frames={checkpointed_frames})"
            )

        return busy, log_frames, checkpointed_frames

    def close(self) -> None:
        if self._connection is None:
            return

        self._connection.close()
        self._connection = None
