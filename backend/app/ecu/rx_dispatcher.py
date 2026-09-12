import logging
import queue
import threading
from typing import Optional

from app.ecu.console_buffer import ConsoleFrameBuffer
from app.ecu.protocol.frame_parser import parse_frame

logger = logging.getLogger(__name__)

QUEUE_POLL_TIMEOUT_S = 0.1

# Same fallback as the old _drain_incoming_frames path so the console keeps
# rendering unparseable traffic with a stable shape.
UNKNOWN_OPCODE = 0
UNPARSED_LABEL = "UNPARSED"


class RxDispatcher:
    """
    Consumer thread that turns raw frames from the RX queue into console entries.

    Kept separate from the reader so CRC/parse work cannot stall the byte pump.
    """

    def __init__(self, frame_queue: "queue.Queue[bytes]", buffer: ConsoleFrameBuffer):
        self._queue = frame_queue
        self._buffer = buffer
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="ecu-rx-dispatcher", daemon=True)
        self._thread.start()
        logger.info("RxDispatcher started.")

    def stop(self, join_timeout_s: float = 1.0) -> None:
        if self._thread is None:
            return
        self._stop_event.set()
        self._thread.join(timeout=join_timeout_s)
        if self._thread.is_alive():
            logger.warning("RxDispatcher thread did not stop within %.1fs.", join_timeout_s)
        self._thread = None
        logger.info("RxDispatcher stopped.")

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                frame = self._queue.get(timeout=QUEUE_POLL_TIMEOUT_S)
            except queue.Empty:
                continue
            try:
                self._handle(frame)
            except Exception as e:
                logger.exception("RxDispatcher failed on frame %s: %s", frame.hex().upper(), e)

    def _handle(self, frame: bytes) -> None:
        parsed = parse_frame(frame)
        if parsed is None:
            opcode, parsed_data = UNKNOWN_OPCODE, UNPARSED_LABEL
        else:
            opcode = parsed.cmd
            parsed_data = f"DATA={parsed.data.hex().upper()} CRC={'OK' if parsed.crc_ok else 'MISMATCH'}"

        self._buffer.append(
            direction="RX",
            opcode=opcode,
            raw_bytes=frame.hex().upper(),
            parsed_data=parsed_data,
        )
