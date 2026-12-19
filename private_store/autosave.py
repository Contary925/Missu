
import asyncio
import logging

from .manager import PrivateStore


logger = logging.getLogger(__name__)


class AutoSaver:
    """
    Periodically saves a PrivateStore without blocking the event loop.

    A failed checkpoint is logged and retried on the next interval.
    stop() waits for any running checkpoint and performs a final save.
    """

    def __init__(
        self,
        store: PrivateStore,
        interval: float = 60.0,
    ):
        if interval <= 0:
            raise ValueError("Autosave interval must be positive")

        self.store = store
        self.interval = interval

        self._stop_event = asyncio.Event()
        self._task: asyncio.Task | None = None
        self._stopped = False
        self.last_error: Exception | None = None


    
    def start(self) -> None:
        if self._task is not None and not self._task.done():
            return

        if self._stopped:
            self._stop_event = asyncio.Event()
            self._task = None
            self._stopped = False

        self._task = asyncio.create_task(
            self._run(),
            name="private-store-autosave",
        )



    async def _run(self) -> None:
        while True:
            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self.interval,
                )
                return

            except asyncio.TimeoutError:
                if not self.store.dirty:
                    continue

                try:
                    await asyncio.to_thread(self.store.save)
                    self.last_error = None

                except Exception as exc:
                    self.last_error = exc
                    logger.exception(
                        "PrivateStore autosave failed"
                    )


    
    async def stop(self) -> None:
        if self._stopped:
            return

        self._stop_event.set()

        if self._task is not None:
            try:
                await self._task
            except Exception as exc:
                self.last_error = exc
                logger.exception(
                    "PrivateStore autosave task terminated unexpectedly"
                )

        # Always attempt a final save, even if the autosave task failed.
        await asyncio.to_thread(self.store.save)

        self.last_error = None
        self._stopped = True
