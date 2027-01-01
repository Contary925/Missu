
import sqlite3

from collections.abc import Callable


class DatabaseSchemaError(RuntimeError):
    pass


Migration = Callable[[sqlite3.Connection], None]


# Migration number -> migration function.
# The first actual database migration will be version 1.
MIGRATIONS: dict[int, Migration] = {}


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
