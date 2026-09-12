import threading
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import List, Literal, Optional

MAX_BUFFER_ENTRIES = 200

Direction = Literal["TX", "RX"]


@dataclass(frozen=True)
class ConsoleFrameEntry:
    id: int
    direction: Direction
    opcode: int
    raw_bytes: str
    parsed_data: Optional[str]
    timestamp: datetime


class ConsoleFrameBuffer:
    """
    In-memory tail of the last UART frames, feeding the Console log screen.

    Deliberately not persisted: this is a live monitor of the serial line, not
    the audit trail. Entries older than MAX_BUFFER_ENTRIES fall off the end.
    """

    def __init__(self, max_entries: int = MAX_BUFFER_ENTRIES):
        self._entries: deque = deque(maxlen=max_entries)
        self._lock = threading.Lock()
        self._next_id = 1

    def append(
        self,
        direction: Direction,
        opcode: int,
        raw_bytes: str,
        parsed_data: Optional[str] = None,
    ) -> ConsoleFrameEntry:
        with self._lock:
            entry = ConsoleFrameEntry(
                id=self._next_id,
                direction=direction,
                opcode=opcode,
                raw_bytes=raw_bytes,
                parsed_data=parsed_data,
                timestamp=datetime.now(),
            )
            self._next_id += 1
            self._entries.append(entry)
            return entry

    def list_entries(self) -> List[ConsoleFrameEntry]:
        """Oldest first, so the console renders top-to-bottom in time order."""
        with self._lock:
            return list(self._entries)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


console_buffer = ConsoleFrameBuffer()
