import logging
import threading
from typing import Optional

logger = logging.getLogger(__name__)


class WorkerThread:
    """
    Base lifecycle manager for background daemon threads controlled by a stop event.
    Subclasses define `_THREAD_NAME` and implement `_run()`.
    """

    _THREAD_NAME: str = "background-worker"

    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.is_running():
            return
        self._start_thread()

    def stop(self, join_timeout_s: float = 1.0) -> None:
        if self._thread is None:
            return
        self._stop_event.set()
        self._thread.join(timeout=join_timeout_s)
        if self._thread.is_alive():
            logger.warning(
                "%s thread did not stop within %.1fs.",
                self.__class__.__name__,
                join_timeout_s,
            )
        self._thread = None
        self._on_stopped()
        logger.info("%s stopped.", self.__class__.__name__)

    def _start_thread(self) -> None:
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run,
            name=self._THREAD_NAME,
            daemon=True,
        )
        self._thread.start()
        logger.info("%s started.", self.__class__.__name__)

    def _on_stopped(self) -> None:
        """Hook called after the worker thread stops; override to release resources."""

    def _run(self) -> None:
        raise NotImplementedError
