"""Process-wide SQLCipher database and repository access."""

from datetime import datetime, timezone
from pathlib import Path

from functions.database.manager import DatabaseManager, DatabaseError
from functions.database.repository import DatabaseRepository


_database_manager: DatabaseManager | None = None
_database_repository: DatabaseRepository | None = None


def initialize_database(
    db_path: str | Path = "data/missu.db",
) -> DatabaseRepository:
    global _database_manager, _database_repository

    if _database_repository is not None:
        return _database_repository

    manager = DatabaseManager(db_path)
    manager.initialize()
    repository = DatabaseRepository(manager.connection)
    recovered_playbacks, recovered_listeners = (
        repository.recover_orphaned_playback_sessions(
            datetime.now(timezone.utc)
        )
    )
    if recovered_playbacks:
        print(
            f"[DATABASE] Recovered {recovered_playbacks} orphaned playback "
            f"session(s) and {recovered_listeners} listening session(s)"
        )

    _database_manager = manager
    _database_repository = repository
    return repository


def get_database_repository() -> DatabaseRepository:
    if _database_repository is None:
        raise DatabaseError("Database runtime has not been initialized")
    return _database_repository


def close_database() -> None:
    global _database_manager, _database_repository

    if _database_manager is not None:
        _database_manager.close()

    _database_manager = None
    _database_repository = None
