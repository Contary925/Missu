
import json
from pathlib import Path

from private_store.manager import PrivateStore


SOURCE = Path("shared/user_data.json")

VAULT = Path("private_store/vault.age")
RECIPIENTS = Path("private_store/recipients.txt")
IDENTITY = Path.home() / ".config/missu/age/identity.txt"


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)

    with SOURCE.open("r", encoding="utf-8") as file:
        legacy_data = json.load(file)

    if not isinstance(legacy_data, dict):
        raise ValueError("Legacy data must be a dictionary")

    for user_id, user_data in legacy_data.items():
        if not isinstance(user_id, str) or not isinstance(user_data, dict):
            raise ValueError("Invalid user record in legacy data")

    store = PrivateStore(
        vault_path=VAULT,
        recipients_path=RECIPIENTS,
        identity_path=IDENTITY,
    )

    try:
        store.acquire_process_lock()
        store.initialize()

        existing = store.snapshot()["discord_users"]

        if existing:
            raise RuntimeError(
                "Migration aborted: destination is not empty"
            )

        for user_id, user_data in legacy_data.items():
            store.set("discord_users", user_id, user_data)

        migrated = store.snapshot()["discord_users"]

        if migrated != legacy_data:
            raise RuntimeError(
                "Migration verification failed in memory"
            )

        store.save()

        print("Migration completed successfully.")
        print(f"Users migrated: {len(migrated)}")
        print(f"Fields migrated: {sum(len(v) for v in migrated.values())}")

    finally:
        store.close()


if __name__ == "__main__":
    main()

