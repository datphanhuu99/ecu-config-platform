import threading
from collections import deque
from datetime import datetime
from typing import Dict, List, Optional

MAX_LOG_ENTRIES = 200


class CommunicationLogBuffer:
    """
    In-memory tail of the last UART frames, feeding the Console log screen.

    Deliberately not persisted: this is a live monitor of the serial line, not
    the audit trail. Entries older than MAX_LOG_ENTRIES fall off the end.
    """

    def __init__(self, max_entries: int = MAX_LOG_ENTRIES):
        self._entries: deque = deque(maxlen=max_entries)
        self._lock = threading.Lock()
        self._next_id = 1

    def append(
        self,
        direction: str,
        command_id: int,
        raw_bytes: str,
        parsed_data: Optional[str] = None,
    ) -> Dict:
        with self._lock:
            entry = {
                "id": self._next_id,
                "direction": direction,
                "command_id": command_id,
                "raw_bytes": raw_bytes,
                "parsed_data": parsed_data,
                "timestamp": datetime.now(),
            }
            self._next_id += 1
            self._entries.append(entry)
            return entry

    def list_entries(self) -> List[Dict]:
        """Oldest first, so the console renders top-to-bottom in time order."""
        with self._lock:
            return list(self._entries)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()


comm_log = CommunicationLogBuffer()
