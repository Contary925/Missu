"""One-time, idempotent import of legacy PrivateStore song ratings."""

from functions.database.repository import DatabaseRepository


def migrate_legacy_song_ratings(store, repository: DatabaseRepository) -> int:
    snapshot = store.snapshot()
    users = snapshot.get("discord_users", {})
    if not isinstance(users, dict):
        raise ValueError("Invalid discord_users section in PrivateStore")

    records = {}
    for user_id, user_data in users.items():
        if not isinstance(user_data, dict):
            raise ValueError(f"Invalid PrivateStore user record: {user_id}")
        if "song_ratings" not in user_data:
            continue
        ratings = user_data["song_ratings"]
        if not isinstance(ratings, dict):
            raise ValueError(f"Invalid song_ratings for user {user_id}")
        records[user_id] = ratings

    imported = repository.import_legacy_song_ratings(records)
    print(
        f"[DATABASE] Imported {imported} legacy song rating record(s) "
        f"from {len(records)} user(s)"
    )
    return imported
