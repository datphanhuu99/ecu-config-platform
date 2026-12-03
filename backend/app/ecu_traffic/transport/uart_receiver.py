import logging
import queue
from typing import Optional

import serial

from app.core.config import get_settings
from app.ecu_traffic.codec.free_text import FREE_TEXT_DELIMITER, decode_free_text
from app.utils.worker_thread import WorkerThread

logger = logging.getLogger(__name__)

# Small reads keep the loop responsive to _stop_event without blocking on the
# port. 100 ms is short enough for a snappy disconnect and long enough that we
# are not busy-waiting when the ECU is quiet.
READ_TIMEOUT_S = get_settings().rx_read_timeout_s
MAX_FRAME_LEN = get_settings().rx_max_frame_bytes


class UartReceiver(WorkerThread):
    """
    Background reader that turns the incoming byte stream into whole COBS (0x00)
    or CRLF-terminated free-style text frames.

    Runs in its own daemon thread so ECU traffic keeps flowing regardless of
    whether any HTTP client is polling. Frames are pushed onto a bounded queue;
    when the queue is full we drop and log rather than block the reader, since
    stopping the reader means losing subsequent frames too.
    """

    _THREAD_NAME = "ecu-rx-reader"
    _FRAME_DELIMITER = 0x00

    def __init__(self, frame_queue: "queue.Queue[bytes]"):
        super().__init__()
        self._queue = frame_queue
        self._serial: Optional[serial.Serial] = None
        self._dropped_count = 0

    @property
    def dropped_count(self) -> int:
        return self._dropped_count

    def start(self, serial_conn: serial.Serial) -> None:
        if self.is_running():
            return
        self._serial = serial_conn
        self._serial.timeout = READ_TIMEOUT_S
        self._start_thread()

    def _on_stopped(self) -> None:
        self._serial = None

    def _run(self) -> None:
        buffer = bytearray()
        while not self._stop_event.is_set():
            try:
                if not self._serial:
                    break
                to_read = max(1, min(self._serial.in_waiting, MAX_FRAME_LEN))
                chunk = self._serial.read(to_read)
            except serial.SerialException as e:
                logger.error("RxReader serial error: %s", e)
                return
            except Exception as e:
                logger.exception("RxReader unexpected error: %s", e)
                return

            if not chunk:
                # Drop bare CR/LF left idle between transmissions so it cannot
                # corrupt a subsequent COBS frame starting on the next burst.
                if buffer and not buffer.strip(FREE_TEXT_DELIMITER):
                    buffer.clear()
                continue

            for b in chunk:
                buffer.append(b)
                if b == self._FRAME_DELIMITER:
                    frame = bytes(buffer)
                    buffer.clear()
                    # Ignore empty frames (just the 0x00 delimiter) which are
                    # often used for synchronization/padding in COBS.
                    if len(frame) > 1:
                        self._push(frame)
                elif (
                    b == 0x0A
                    and len(buffer) > len(FREE_TEXT_DELIMITER)
                    and buffer[-2] == 0x0D
                    and decode_free_text(bytes(buffer)) is not None
                ):
                    frame = bytes(buffer)
                    buffer.clear()
                    self._push(frame)
                elif len(buffer) > MAX_FRAME_LEN:
                    self._dropped_count += 1
                    logger.warning(
                        "RxReader buffer exceeded MAX_FRAME_LEN (%d bytes). Resetting buffer (total dropped=%d).",
                        MAX_FRAME_LEN,
                        self._dropped_count,
                    )
                    buffer.clear()

    def _push(self, frame: bytes) -> None:
        try:
            self._queue.put_nowait(frame)
        except queue.Full:
            self._dropped_count += 1
            logger.warning(
                "RxReader queue full, dropped frame (total dropped=%d).",
                self._dropped_count,
            )
