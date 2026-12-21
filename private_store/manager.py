
import json
import threading

from pathlib import Path
from typing import Any

from .crypto import (
    CryptoError,
    encrypt_bytes,
    decrypt_bytes,
    atomic_write,
)

import os
import fcntl
import stat


class PrivateStoreError(RuntimeError):
    pass


class PrivateStore:
    def __init__(
        self,
        vault_path: Path,
        recipients_path: Path,
        identity_path: Path,
    ):
        self.vault_path = Path(vault_path)
        self.recipients_path = Path(recipients_path)
        self.identity_path = Path(identity_path)

        self._lock = threading.RLock()
        self._data: dict[str, Any] = {}
        self._loaded = False
        self._dirty = False
        self._process_lock_fd = None

    @property
    def loaded(self) -> bool:
        with self._lock:
            return self._loaded

    @property
    def dirty(self) -> bool:
        with self._lock:
            return self._dirty

    def initialize(self, allow_create: bool = False) -> None:
        with self._lock:
            if self._process_lock_fd is None:
                raise PrivateStoreError(
                    "Process lock must be acquired before initialization"
                )
            if self._loaded:
                return

            if not self.recipients_path.is_file():
                raise PrivateStoreError("Recipients file missing")

            if not self.identity_path.is_file():
                raise PrivateStoreError("Identity file missing")

            if self.vault_path.exists():
                try:
                    ciphertext = self.vault_path.read_bytes()

                    raw = decrypt_bytes(
                        ciphertext,
                        self.identity_path,
                    )

                    data = json.loads(raw)

                except (CryptoError, json.JSONDecodeError,
                        UnicodeDecodeError, OSError) as e:
                    raise PrivateStoreError(
                        "Existing vault could not be loaded"
                    ) from e

                if not isinstance(data, dict):
                    raise PrivateStoreError("Invalid vault format")

                if type(data.get("version")) is not int or data["version"] != 1:
                    raise PrivateStoreError("Unsupported vault schema version")

                # required_categories = (
                #     "ai_history",
                #     "user_memory",
                #     "user_notes",
                #     "discord_users",
                #     "pos_saves",
                # )

                # for category in required_categories:
                #     if category not in data:
                #         raise PrivateStoreError(
                #             f"Missing required vault category: {category}"
                #         )

                #     if not isinstance(data[category], dict):
                #         raise PrivateStoreError(
                #             f"Invalid vault category: {category}"
                #         )








                required_categories = (
                    "ai_history",
                    "user_memory",
                    "user_notes",
                    "discord_users",
                )

                for category in required_categories:
                    if category not in data:
                        raise PrivateStoreError(
                            f"Missing required vault category: {category}"
                        )

                    if not isinstance(data[category], dict):
                        raise PrivateStoreError(
                            f"Invalid vault category: {category}"
                        )

                # Миграция старой схемы
                if "pos_saves" not in data:
                    data["pos_saves"] = {}
                    self._dirty = True
                elif not isinstance(data["pos_saves"], dict):
                    raise PrivateStoreError("Invalid vault category: pos_saves")













                self._data = data

            else:
                if not allow_create:
                    raise PrivateStoreError(
                        "Vault does not exist. Explicit initialization required."
                    )

                self._data = {
                    "version": 1,
                    "ai_history": {},
                    "user_memory": {},
                    "user_notes": {},
                    "discord_users": {},
                    "pos_saves": {},
                }

                self._dirty = True

            self._loaded = True

    def get(
        self,
        category: str,
        key: str,
        default=None,
    ):
        with self._lock:
            self._ensure_loaded()

            section = self._data.get(category)

            if not isinstance(section, dict):
                raise PrivateStoreError(
                    f"Invalid category: {category}"
                )

            value = section.get(key, default)

            # Return an independent JSON-compatible copy.
            return json.loads(
                json.dumps(
                    value,
                    ensure_ascii=False,
                    allow_nan=False,
                )
            )

    def set(
        self,
        category: str,
        key: str,
        value: Any,
    ) -> None:
        with self._lock:
            self._ensure_loaded()

            section = self._data.get(category)

            if not isinstance(section, dict):
                raise PrivateStoreError(
                    f"Invalid category: {category}"
                )

            if not isinstance(key, str):
                raise TypeError("Storage keys must be strings")

            # Validate JSON compatibility immediately.
            try:
                json.dumps(value, ensure_ascii=False, allow_nan=False)
            except (TypeError, ValueError) as e:
                raise PrivateStoreError(
                    "Value is not JSON serializable"
                ) from e

            section[key] = json.loads(
                json.dumps(value, ensure_ascii=False, allow_nan=False)
            )
            self._dirty = True


    def update_field(
        self,
        category: str,
        key: str,
        field: str,
        value: Any,
    ) -> None:
        with self._lock:
            self._ensure_loaded()

            if not isinstance(category, str):
                raise TypeError("Storage categories must be strings")

            if not isinstance(key, str):
                raise TypeError("Storage keys must be strings")

            if not isinstance(field, str):
                raise TypeError("Field names must be strings")

            section = self._data.get(category)

            if not isinstance(section, dict):
                raise PrivateStoreError(
                    f"Invalid category: {category}"
                )

            if key not in section:
                record = {}
            else:
                record = section[key]

                if not isinstance(record, dict):
                    raise PrivateStoreError(
                        f"Invalid record: {category}/{key}"
                    )

            try:
                safe_value = json.loads(
                    json.dumps(
                        value,
                        ensure_ascii=False,
                        allow_nan=False,
                    )
                )
            except (TypeError, ValueError, RecursionError) as e:
                raise PrivateStoreError(
                    "Value is not JSON serializable"
                ) from e

            record[field] = safe_value
            section[key] = record
            self._dirty = True


    def mutate_field(
        self,
        category: str,
        key: str,
        field: str,
        mutator,
        default=None,
    ):
        with self._lock:
            self._ensure_loaded()

            if not isinstance(category, str):
                raise TypeError("Storage categories must be strings")

            if not isinstance(key, str):
                raise TypeError("Storage keys must be strings")

            if not isinstance(field, str):
                raise TypeError("Field names must be strings")

            section = self._data.get(category)

            if not isinstance(section, dict):
                raise PrivateStoreError(
                    f"Invalid category: {category}"
                )

            if key not in section:
                record = {}
            else:
                record = section[key]

                if not isinstance(record, dict):
                    raise PrivateStoreError(
                        f"Invalid record: {category}/{key}"
                    )

            current = record.get(field, default)

            try:
                current_copy = json.loads(
                    json.dumps(
                        current,
                        ensure_ascii=False,
                        allow_nan=False,
                    )
                )

                result = mutator(current_copy)

                updated = json.loads(
                    json.dumps(
                        current_copy,
                        ensure_ascii=False,
                        allow_nan=False,
                    )
                )

            except (TypeError, ValueError, RecursionError) as e:
                raise PrivateStoreError(
                    "Field mutation produced invalid JSON data"
                ) from e

            record[field] = updated
            section[key] = record
            self._dirty = True

            return result


    def delete(self, category: str, key: str) -> bool:
        with self._lock:
            self._ensure_loaded()
            
            if not isinstance(category, str):
                raise TypeError("Storage categories must be strings")

            if not isinstance(key, str):
                raise TypeError("Storage keys must be strings")

            section = self._data.get(category)

            if not isinstance(section, dict):
                raise PrivateStoreError(
                    f"Invalid category: {category}"
                )

            if key not in section:
                return False

            del section[key]
            self._dirty = True

            return True

    def snapshot(self) -> dict:
        with self._lock:
            self._ensure_loaded()

            return json.loads(
                json.dumps(
                    self._data,
                    ensure_ascii=False,
                    allow_nan=False,
                )
            )

    def save(self) -> None:
        with self._lock:
            self._ensure_loaded()

            if not self._dirty:
                return

            try:
                plaintext = json.dumps(
                    self._data,
                    ensure_ascii=False,
                    indent=2,
                    allow_nan=False,
                ).encode("utf-8")

                ciphertext = encrypt_bytes(
                    plaintext,
                    self.recipients_path,
                )

                # Verify the newly generated ciphertext before
                # replacing the existing vault.
                verification = decrypt_bytes(
                    ciphertext,
                    self.identity_path,
                )

                if verification != plaintext:
                    raise PrivateStoreError(
                        "Vault encryption verification failed"
                    )

                atomic_write(
                    self.vault_path,
                    ciphertext,
                    permissions=0o600,
                )

            except (
                CryptoError,
                OSError,
                ValueError,
                TypeError,
                RecursionError,
            ) as e:
                raise PrivateStoreError(
                    "Failed to save private vault"
                ) from e

            self._dirty = False

    def _ensure_loaded(self) -> None:
        if not self._loaded:
            raise PrivateStoreError(
                "PrivateStore has not been initialized"
            )
        if self._process_lock_fd is None:
            raise PrivateStoreError(
                "Process lock is not held"
            )

    def acquire_process_lock(self) -> None:
        """
        Acquire an exclusive lock for the entire lifetime of this store.
        Must be called before initialize().
        """
        with self._lock:
            if self._process_lock_fd is not None:
                return

            self.vault_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            lock_path = self.vault_path.with_name(
                f".{self.vault_path.name}.lock"
            )

            flags = os.O_CREAT | os.O_RDWR
            flags |= getattr(os, "O_NOFOLLOW", 0)

            fd = None

            try:
                fd = os.open(lock_path, flags, 0o600)
                os.fchmod(fd, 0o600)

                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise PrivateStoreError(
                        "Lock path is not a regular file"
                    )

                try:
                    fcntl.flock(
                        fd,
                        fcntl.LOCK_EX | fcntl.LOCK_NB,
                    )
                except BlockingIOError as e:
                    raise PrivateStoreError(
                        "Another Missu process already holds the vault lock"
                    ) from e

                self._process_lock_fd = fd
                fd = None

            finally:
                if fd is not None:
                    os.close(fd)


    def release_process_lock(self) -> None:
        """Release the process lock."""
        with self._lock:
            if self._process_lock_fd is None:
                return

            fd = self._process_lock_fd
            self._process_lock_fd = None

            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            finally:
                os.close(fd)


    def close(self) -> None:
        """Release resources when the store is no longer needed."""
        self.release_process_lock()
