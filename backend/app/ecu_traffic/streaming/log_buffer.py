import logging
import threading
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, List, Literal, Optional, Union, Dict, Any

from app.core.config import settings

logger = logging.getLogger(__name__)

Direction = Literal["TX", "RX"]

EntrySubscriber = Callable[["LogEntry"], None]


@dataclass(frozen=True)
class LogEntry:
    id: uuid.UUID
    direction: Direction
    raw_frame_hex: str
    parsed_data: Optional[Union[Dict[str, Any], str]]
    timestamp: datetime
    port: Optional[str] = None


class LogBuffer:
    """
    In-memory tail of the last UART frames, feeding the Console log screen.

    Deliberately not persisted: this is a live monitor of the serial line, not
    the audit trail. Entries older than MAX_BUFFER_ENTRIES fall off the end.
    Subscribers are notified outside the ring lock so a slow observer cannot
    block appenders.
    """

    def __init__(self, max_entries: int = settings.log_buffer_max_entries):
        self._entries: deque = deque(maxlen=max_entries)
        self._lock = threading.Lock()
        self._subscribers: List[EntrySubscriber] = []
        self._subscribers_lock = threading.Lock()

    def append(
        self,
        direction: Direction,
        raw_frame_hex: str,
        parsed_data: Optional[Union[Dict[str, Any], str]] = None,
        port: Optional[str] = None,
    ) -> LogEntry:
        with self._lock:
            entry = LogEntry(
                id=uuid.uuid4(),
                direction=direction,
                raw_frame_hex=raw_frame_hex,
                parsed_data=parsed_data,
                timestamp=datetime.now(timezone.utc),
                port=port,
            )
            self._entries.append(entry)
        self._notify(entry)
        return entry

    def list_entries(self) -> List[LogEntry]:
        """Oldest first, so the console renders top-to-bottom in time order."""
        with self._lock:
            return list(self._entries)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def subscribe(self, callback: EntrySubscriber) -> None:
        with self._subscribers_lock:
            self._subscribers.append(callback)

    def unsubscribe(self, callback: EntrySubscriber) -> None:
        with self._subscribers_lock:
            try:
                self._subscribers.remove(callback)
            except ValueError:
                pass

    def _notify(self, entry: "LogEntry") -> None:
        with self._subscribers_lock:
            snapshot = list(self._subscribers)
        for cb in snapshot:
            try:
                cb(entry)
            except Exception:
                logger.exception("Log buffer subscriber raised on entry id=%s", entry.id)


log_buffer = LogBuffer()
