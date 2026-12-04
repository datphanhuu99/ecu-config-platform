import json
import logging
import queue
from logging.handlers import QueueListener, RotatingFileHandler
from pathlib import Path
from typing import Optional

from app.core.config import settings
from app.ecu_traffic.streaming.log_buffer import LogEntry

logger = logging.getLogger(__name__)


def format_traffic_entry(entry: LogEntry) -> str:
    parsed = entry.parsed_data if isinstance(entry.parsed_data, dict) else {}
    success = parsed.get("success")
    status_label = "OK " if success is True else ("ERR" if success is False else "RAW")
    command = parsed.get("command", "Unknown")
    raw_cmd_hex = parsed.get("raw_cmd_hex", "")
    data_json = json.dumps(parsed.get("data"), ensure_ascii=False)
    message_json = json.dumps(parsed.get("message"), ensure_ascii=False)

    port_part = f" | port={entry.port}" if entry.port else ""
    return (
        f"{entry.timestamp.isoformat()} | {entry.direction} | {status_label}{port_part} | "
        f"cmd={json.dumps(command, ensure_ascii=False)} | "
        f"frame={entry.raw_frame_hex} | raw_cmd={raw_cmd_hex} | "
        f"data={data_json} | msg={message_json} | id={entry.id}"
    )


class TrafficFileLogger:
    """
    Persists TX/RX LogEntry events into a size-rotated log file for debugging.

    Uses a bounded in-memory queue and a background QueueListener thread so file
    writes and multi-file rollovers never stall the UART dispatcher or HTTP threads.
    """

    def __init__(
        self,
        log_path: Optional[str] = None,
        max_bytes: Optional[int] = None,
        backup_count: Optional[int] = None,
        enabled: Optional[bool] = None,
        queue_maxsize: Optional[int] = None,
    ):
        self._enabled = settings.traffic_log_enabled if enabled is None else enabled
        self._log_path = Path(log_path or settings.traffic_log_path)
        self._max_bytes = settings.traffic_log_max_bytes if max_bytes is None else max_bytes
        self._backup_count = (
            settings.traffic_log_backup_count if backup_count is None else backup_count
        )
        self._queue_maxsize = (
            settings.rx_queue_maxsize if queue_maxsize is None else queue_maxsize
        )
        self._queue: Optional["queue.Queue[logging.LogRecord]"] = None
        self._handler: Optional[RotatingFileHandler] = None
        self._listener: Optional[QueueListener] = None
        self._dropped_count = 0

    @property
    def is_active(self) -> bool:
        return self._listener is not None

    @property
    def dropped_count(self) -> int:
        return self._dropped_count

    def start(self) -> bool:
        if not self._enabled:
            return False
        if self._listener is not None:
            return True
        try:
            self._log_path.parent.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(
                filename=self._log_path,
                maxBytes=self._max_bytes,
                backupCount=self._backup_count,
                encoding="utf-8",
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            record_queue: "queue.Queue[logging.LogRecord]" = queue.Queue(
                maxsize=self._queue_maxsize
            )
            listener = QueueListener(record_queue, handler, respect_handler_level=False)
            listener.start()
            self._queue = record_queue
            self._handler = handler
            self._listener = listener
            return True
        except OSError as e:
            logger.error("Failed to initialize traffic log file at %s: %s", self._log_path, e)
            return False

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None
        if self._handler is not None:
            self._handler.close()
            self._handler = None
        self._queue = None

    def on_entry(self, entry: LogEntry) -> None:
        record_queue = self._queue
        if record_queue is None:
            return
        record = logging.LogRecord(
            name="ecu.traffic",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg=format_traffic_entry(entry),
            args=(),
            exc_info=None,
        )
        try:
            record_queue.put_nowait(record)
        except queue.Full:
            self._dropped_count += 1
            logger.warning(
                "TrafficFileLogger queue full, dropped log entry (total dropped=%d).",
                self._dropped_count,
            )


traffic_file_logger = TrafficFileLogger()
