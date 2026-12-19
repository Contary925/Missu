
import os
import shutil
import subprocess
import tempfile

from pathlib import Path


class CryptoError(RuntimeError):
    """Base exception for encryption-related errors."""


def _find_age() -> str:
    age = shutil.which("age")

    if age is None:
        raise CryptoError("age executable not found")

    return age


def encrypt_bytes(
    plaintext: bytes,
    recipients_file: Path,
) -> bytes:
    recipients_file = Path(recipients_file)

    if not recipients_file.is_file():
        raise CryptoError("Recipients file does not exist")

    result = subprocess.run(
        [
            _find_age(),
            "-R", str(recipients_file),
        ],
        input=plaintext,
        capture_output=True,
        check=False,
    )

    if result.returncode != 0:
        raise CryptoError(
            f"Encryption failed: {result.stderr.decode(errors='replace')[:500]}"
        )

    if not result.stdout:
        raise CryptoError("Encryption produced empty output")

    return result.stdout


def decrypt_bytes(
    ciphertext: bytes,
    identity_file: Path,
) -> bytes:
    identity_file = Path(identity_file)

    if not identity_file.is_file():
        raise CryptoError("Identity file does not exist")

    result = subprocess.run(
        [
            _find_age(),
            "-d",
            "-i", str(identity_file),
        ],
        input=ciphertext,
        capture_output=True,
        check=False,
    )

    if result.returncode != 0:
        raise CryptoError(
            "Decryption failed. Check identity and encrypted data."
        )

    return result.stdout


def atomic_write(
    destination: Path,
    content: bytes,
    permissions: int = 0o600,
) -> None:
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    temp_path = None
    fd = None

    try:
        fd, temp_name = tempfile.mkstemp(
            prefix=".private-store-",
            dir=destination.parent,
        )
        temp_path = Path(temp_name)

        os.fchmod(fd, permissions)

        file = os.fdopen(fd, "wb")
        fd = None

        with file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temp_path, destination)
        temp_path = None

        dir_fd = os.open(destination.parent, os.O_RDONLY)

        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)

    finally:
        if fd is not None:
            os.close(fd)

        if temp_path is not None:
            temp_path.unlink(missing_ok=True)