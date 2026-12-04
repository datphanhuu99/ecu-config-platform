import logging
import queue
from typing import Optional

from app.ecu_traffic.codec.frame_parser import parse_frame
from app.ecu_traffic.codec.free_text import decode_free_text
from app.ecu_traffic.dispatcher.rx_payload_parser import parse_rx_payload
from app.ecu_traffic.dispatcher.rx_registry import rx_registry
from app.ecu_traffic.streaming.log_buffer import LogBuffer
from app.utils.worker_thread import WorkerThread

logger = logging.getLogger(__name__)


class RxDispatcher(WorkerThread):
    """
    Consumer thread that turns raw frames from the RX queue into console entries.

    Kept separate from the reader so CRC/parse work cannot stall the byte pump.
    """

    _THREAD_NAME = "ecu-rx-dispatcher"
    _QUEUE_POLL_TIMEOUT_S = 0.1

    def __init__(self, frame_queue: "queue.Queue[bytes]", buffer: LogBuffer, port: Optional[str] = None):
        super().__init__()
        self._queue = frame_queue
        self._buffer = buffer
        self._port = port

    def set_port(self, port: Optional[str]) -> None:
        self._port = port

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                frame = self._queue.get(timeout=self._QUEUE_POLL_TIMEOUT_S)
            except queue.Empty:
                continue
            try:
                self._handle(frame)
            except Exception as e:
                logger.exception("RxDispatcher failed on frame %s: %s", frame.hex().upper(), e)

    def _handle(self, frame: bytes) -> None:
        free_text = decode_free_text(frame)
        if free_text is not None:
            parsed_data = {
                "success": True,
                "command": "FREE TEXT",
                "data": {"text": free_text},
                "message": None,
                "raw_cmd_hex": frame.hex().upper(),
            }
            self._buffer.append(
                direction="RX",
                raw_frame_hex=frame.hex().upper(),
                parsed_data=parsed_data,
                port=self._port,
            )
            return

        parsed = parse_frame(frame)
        if parsed is None:
            parsed_data = {
                "success": False,
                "command": "Unknown",
                "data": None,
                "message": "Malformed frame: unable to decode COBS delimiter or frame header.",
                "raw_cmd_hex": frame.hex().upper(),
            }
        else:
            opcode = parsed.cmd
            raw_cmd_hex = parsed.raw_cmd.hex().upper()
            schema, warning = rx_registry.find_command(opcode, len(parsed.data))

            if schema is not None:
                command_name = f"{schema.name} (0x{opcode:02X})"
            else:
                command_name = f"Unknown (0x{opcode:02X})"

            if not parsed.crc_ok:
                parsed_data = {
                    "success": False,
                    "command": command_name,
                    "data": None,
                    "message": "CRC16 checksum mismatch. Packet may be corrupted.",
                    "raw_cmd_hex": raw_cmd_hex,
                }
            elif schema is None:
                parsed_data = {
                    "success": False,
                    "command": command_name,
                    "data": None,
                    "message": f"Command opcode 0x{opcode:02X} ({opcode}) is not defined.",
                    "raw_cmd_hex": raw_cmd_hex,
                }
            elif warning:
                parsed_data = {
                    "success": False,
                    "command": command_name,
                    "data": None,
                    "message": warning,
                    "raw_cmd_hex": raw_cmd_hex,
                }
            else:
                decoded = parse_rx_payload(parsed.data, schema)
                parsed_data = {
                    "success": True,
                    "command": command_name,
                    "data": decoded,
                    "message": None,
                    "raw_cmd_hex": raw_cmd_hex,
                }

        self._buffer.append(
            direction="RX",
            raw_frame_hex=frame.hex().upper(),
            parsed_data=parsed_data,
            port=self._port,
        )
