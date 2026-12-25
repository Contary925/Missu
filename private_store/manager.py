import fcntl
import json
import os
import stat
import threading

from pathlib import Path
from typing import Any

from .crypto import (
    CryptoError,
    atomic_write,
    decrypt_bytes,
    encrypt_bytes,
)


class PrivateStoreError(RuntimeError):
    pass


class PrivateStore:
    """Generic encrypted JSON store with application-defined sections.

    The vault format remains version 1. The only reserved top-level key is
    ``version``; every other top-level key is a dictionary containing data.
    New sections are created automatically by write operations.
    """

    SCHEMA_VERSION = 1
    RESERVED_KEYS = frozenset({"version"})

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
                    raw = decrypt_bytes(ciphertext, self.identity_path)
                    data = json.loads(raw)
                except (
                    CryptoError,
                    json.JSONDecodeError,
                    UnicodeDecodeError,
                    OSError,
                ) as exc:
                    raise PrivateStoreError(
                        "Existing vault could not be loaded"
                    ) from exc

                if not isinstance(data, dict):
                    raise PrivateStoreError("Invalid vault format")
                if (
                    type(data.get("version")) is not int
                    or data["version"] != self.SCHEMA_VERSION
                ):
                    raise PrivateStoreError(
                        "Unsupported vault schema version"
                    )

                # Existing v1 vaults are accepted unchanged. No known list of
                # application sections is required: applications may add more.
                for section_name, section_data in data.items():
                    if section_name in self.RESERVED_KEYS:
                        continue
                    if not isinstance(section_name, str) or not isinstance(
                        section_data, dict
                    ):
                        raise PrivateStoreError(
                            f"Invalid vault section: {section_name!r}"
                        )

                self._data = data
            else:
                if not allow_create:
                    raise PrivateStoreError(
                        "Vault does not exist. Explicit initialization required."
                    )
                self._data = {"version": self.SCHEMA_VERSION}
                self._dirty = True

            self._loaded = True

    @staticmethod
    def _json_copy(value: Any, error_message: str):
        try:
            return json.loads(
                json.dumps(
                    value,
                    ensure_ascii=False,
                    allow_nan=False,
                )
            )
        except (TypeError, ValueError, RecursionError) as exc:
            raise PrivateStoreError(error_message) from exc

    def _validate_section_name(self, category: str) -> None:
        if not isinstance(category, str):
            raise TypeError("Storage section names must be strings")
        if not category:
            raise ValueError("Storage section names cannot be empty")
        if category in self.RESERVED_KEYS:
            raise PrivateStoreError(
                f"Reserved vault field cannot be used as a section: {category}"
            )

    def _get_or_create_section(self, category: str) -> dict:
        self._validate_section_name(category)

        if category not in self._data:
            self._data[category] = {}
            self._dirty = True
        elif not isinstance(self._data[category], dict):
            raise PrivateStoreError(f"Invalid vault section: {category}")

        return self._data[category]

    def ensure_section(self, category: str) -> None:
        """Create an empty section if absent; otherwise leave it unchanged."""
        with self._lock:
            self._ensure_loaded()
            self._get_or_create_section(category)

    def get(
        self,
        category: str,
        key: str,
        default=None,
    ):
        with self._lock:
            self._ensure_loaded()
            self._validate_section_name(category)

            # Reads do not create sections. A missing section behaves like a
            # missing key and returns an independent copy of the default.
            if category not in self._data:
                return self._json_copy(
                    default,
                    "Default value is not JSON serializable",
                )
            section = self._data[category]
            if not isinstance(section, dict):
                raise PrivateStoreError(f"Invalid vault section: {category}")

            return self._json_copy(
                section.get(key, default),
                "Stored value is not valid JSON data",
            )

    def set(
        self,
        category: str,
        key: str,
        value: Any,
    ) -> None:
        with self._lock:
            self._ensure_loaded()
            if not isinstance(key, str):
                raise TypeError("Storage keys must be strings")

            safe_value = self._json_copy(
                value,
                "Value is not JSON serializable",
            )
            section = self._get_or_create_section(category)
            section[key] = safe_value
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
            if not isinstance(key, str):
                raise TypeError("Storage keys must be strings")
            if not isinstance(field, str):
                raise TypeError("Field names must be strings")

            section = self._get_or_create_section(category)
            if key not in section:
                record = {}
            else:
                record = section[key]
                if not isinstance(record, dict):
                    raise PrivateStoreError(
                        f"Invalid record: {category}/{key}"
                    )

            record[field] = self._json_copy(
                value,
                "Value is not JSON serializable",
            )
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
            if not isinstance(key, str):
                raise TypeError("Storage keys must be strings")
            if not isinstance(field, str):
                raise TypeError("Field names must be strings")
            if not callable(mutator):
                raise TypeError("Mutator must be callable")

            section = self._get_or_create_section(category)
            if key not in section:
                record = {}
            else:
                record = section[key]
                if not isinstance(record, dict):
                    raise PrivateStoreError(
                        f"Invalid record: {category}/{key}"
                    )

            current_copy = self._json_copy(
                record.get(field, default),
                "Current field value is not valid JSON data",
            )
            result = mutator(current_copy)
            updated = self._json_copy(
                current_copy,
                "Field mutation produced invalid JSON data",
            )

            section[key] = {**record, field: updated}
            self._dirty = True
            return result

    def delete(self, category: str, key: str) -> bool:
        with self._lock:
            self._ensure_loaded()
            self._validate_section_name(category)

            section = self._data.get(category)
            if section is None:
                return False
            if not isinstance(section, dict):
                raise PrivateStoreError(f"Invalid vault section: {category}")
            if key not in section:
                return False

            del section[key]
            self._dirty = True
            return True

    def snapshot(self) -> dict:
        with self._lock:
            self._ensure_loaded()
            return self._json_copy(
                self._data,
                "Vault contains invalid JSON data",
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

                # Verify the generated ciphertext before replacing the vault.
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
            ) as exc:
                raise PrivateStoreError(
                    "Failed to save private vault"
                ) from exc

            self._dirty = False

    def _ensure_loaded(self) -> None:
        if not self._loaded:
            raise PrivateStoreError(
                "PrivateStore has not been initialized"
            )
        if self._process_lock_fd is None:
            raise PrivateStoreError("Process lock is not held")

    def acquire_process_lock(self) -> None:
        """Acquire an exclusive lock for the entire lifetime of this store."""
        with self._lock:
            if self._process_lock_fd is not None:
                return

            self.vault_path.parent.mkdir(parents=True, exist_ok=True)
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
                    raise PrivateStoreError("Lock path is not a regular file")

                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError as exc:
                    raise PrivateStoreError(
                        "Another Missu process already holds the vault lock"
                    ) from exc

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
