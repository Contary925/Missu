
import asyncio
import logging

from pathlib import Path

from .manager import PrivateStore
from .autosave import AutoSaver

from .sync import sync_on_shutdown
from functions.database.runtime import database_sync_guard

logger = logging.getLogger(__name__)


def _sync_database_and_git() -> bool:
    with database_sync_guard():
        return sync_on_shutdown()

_store = None
_autosaver = None
_sync_lock = asyncio.Lock()

def get_sync_lock() -> asyncio.Lock:
    return _sync_lock

def prepare_private_store(
    identity_path: Path,
    preflight=None,
) -> PrivateStore:
    """
    Create the store, acquire the process lock
    and perform startup synchronization.
    """

    store = PrivateStore(
        vault_path=Path("private_store/vault.age"),
        recipients_path=Path("private_store/recipients.txt"),
        identity_path=Path(identity_path),
    )

    try:
        store.acquire_process_lock()

        if preflight is not None and not preflight():
            raise RuntimeError("Startup preflight failed")

        return store

    except Exception:
        store.close()
        raise


def attach_private_store(
    client,
    store: PrivateStore,
    interval: float = 60.0,
) -> AutoSaver:
    """
    Initialize the vault and attach its lifecycle
    to the Discord client.
    """

    global _store, _autosaver

    if _store is not None:
        raise RuntimeError("PrivateStore runtime is already initialized")

    try:
        store.initialize()
        autosaver = AutoSaver(store, interval=interval)

        original_close = client.close
        close_lock = asyncio.Lock()
        close_completed = False

        async def managed_close():
            nonlocal close_completed

            async with close_lock:
                if close_completed:
                    return

                async with _sync_lock:
                    discord_closed = False

                    try:
                        # Close active playback/listening intervals before
                        # taking the database snapshot for Git.
                        from functions.music.session_tracker import (
                            close_all_playback_sessions,
                        )
                        close_all_playback_sessions("stopped")

                        # Save all pending private data first.
                        await autosaver.stop()

                        # Checkpoint SQLCipher and keep repository operations
                        # blocked until the Git snapshot has been pushed.
                        sync_ok = await asyncio.to_thread(
                            _sync_database_and_git
                        )

                        if not sync_ok:
                            raise RuntimeError(
                                "GitHub synchronization failed. "
                                "Discord remains connected and the vault lock "
                                "is preserved. Retry shutdown after resolving "
                                "the synchronization problem."
                            )

                        # Close Discord only after successful synchronization.
                        await original_close()
                        discord_closed = True

                        # Release the vault lock last.
                        store.close()
                        close_completed = True

                    except Exception:
                        # If shutdown did not close Discord, resume autosaving.
                        if not discord_closed:
                            autosaver.start()
                        raise

        client.close = managed_close

    except Exception:
        store.close()
        raise

    _store = store
    _autosaver = autosaver

    logger.info("PrivateStore runtime initialized")

    return autosaver


def get_autosaver() -> AutoSaver:
    if _autosaver is None:
        raise RuntimeError("PrivateStore runtime is not initialized")

    return _autosaver

def get_store() -> PrivateStore:
    if _store is None:
        raise RuntimeError(
            "PrivateStore runtime is not initialized"
        )

    return _store


def start_autosave() -> None:
    get_autosaver().start()
