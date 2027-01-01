#!/usr/bin/env python3
"""Remove legacy song ratings from the encrypted PrivateStore vault.

Safe by default: without --apply, this script only reports what would change.
Stop Missu before running it. An encrypted backup is created before any write.
"""

import argparse
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

# When executed as `python scripts/<name>.py`, Python puts `scripts/`
# rather than the project root on sys.path.
if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from private_store.crypto import decrypt_bytes
from private_store.manager import PrivateStore


PROJECT_ROOT = Path(__file__).resolve().parents[1]
VAULT_PATH = PROJECT_ROOT / "private_store" / "vault.age"
RECIPIENTS_PATH = PROJECT_ROOT / "private_store" / "recipients.txt"


def resolve_identity_path() -> Path:
    load_dotenv(PROJECT_ROOT / ".env", override=True)
    identity_value = os.environ.get("AGE_IDENTITY_PATH")
    if not identity_value:
        raise RuntimeError("AGE_IDENTITY_PATH is not configured in .env")

    identity_path = Path(identity_value).expanduser()
    if not identity_path.is_absolute():
        identity_path = (PROJECT_ROOT / identity_path).resolve()
    if not identity_path.is_file():
        raise RuntimeError(f"Age identity file not found: {identity_path}")
    return identity_path


def create_encrypted_backup() -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = VAULT_PATH.with_name(f"vault.age.pre-ratings-cleanup.{timestamp}.bak")
    if backup_path.exists():
        raise RuntimeError(f"Backup already exists: {backup_path}")

    shutil.copy2(VAULT_PATH, backup_path)
    os.chmod(backup_path, 0o600)
    if backup_path.stat().st_size != VAULT_PATH.stat().st_size:
        backup_path.unlink(missing_ok=True)
        raise RuntimeError("Backup size verification failed")
    return backup_path


def verify_saved_vault(identity_path: Path, expected_removed: int) -> None:
    plaintext = decrypt_bytes(VAULT_PATH.read_bytes(), identity_path)
    data = json.loads(plaintext)

    if not isinstance(data, dict):
        raise RuntimeError("Saved vault has an invalid top-level structure")

    users = data.get("discord_users", {})
    if not isinstance(users, dict):
        raise RuntimeError("Saved vault has an invalid discord_users section")

    remaining = [
        user_id
        for user_id, user_data in users.items()
        if isinstance(user_data, dict) and "song_ratings" in user_data
    ]
    if remaining:
        raise RuntimeError(
            f"Verification failed: legacy ratings remain for {len(remaining)} user(s)"
        )

    print(f"Verified encrypted vault; removed legacy field(s): {expected_removed}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="write the cleanup (default is a dry run)",
    )
    args = parser.parse_args()

    if not VAULT_PATH.is_file():
        raise RuntimeError(f"Vault not found: {VAULT_PATH}")
    if not RECIPIENTS_PATH.is_file():
        raise RuntimeError(f"Recipients file not found: {RECIPIENTS_PATH}")

    identity_path = resolve_identity_path()
    store = PrivateStore(VAULT_PATH, RECIPIENTS_PATH, identity_path)

    try:
        store.acquire_process_lock()
        store.initialize()

        snapshot = store.snapshot()
        users = snapshot.get("discord_users", {})
        if not isinstance(users, dict):
            raise RuntimeError("Invalid discord_users section in vault")

        affected = [
            user_id
            for user_id, user_data in users.items()
            if isinstance(user_data, dict) and "song_ratings" in user_data
        ]
        total_ratings = sum(
            len(users[user_id]["song_ratings"])
            for user_id in affected
            if isinstance(users[user_id]["song_ratings"], dict)
        )

        print(f"Users with legacy song_ratings: {len(affected)}")
        print(f"Legacy rating entries found: {total_ratings}")

        if not args.apply:
            print("Dry run only. No vault data was changed.")
            print("After stopping Missu, rerun with --apply to perform cleanup.")
            return 0

        if not affected:
            print("Nothing to clean up; vault was not modified.")
            return 0

        backup_path = create_encrypted_backup()
        print(f"Encrypted backup created: {backup_path}")

        for user_id in affected:
            user_data = users[user_id]
            updated_record = dict(user_data)
            del updated_record["song_ratings"]
            store.set("discord_users", user_id, updated_record)

        store.save()
        verify_saved_vault(identity_path, len(affected))
        print("Legacy song ratings successfully removed from vault.age.")
        print("The encrypted backup was retained unchanged.")
        return 0

    finally:
        store.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
