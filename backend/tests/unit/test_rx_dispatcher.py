import queue
import time

from app.ecu.console_buffer import ConsoleFrameBuffer
from app.ecu.rx_dispatcher import RxDispatcher
from app.ecu.protocol.frame_builder import build_frame


def _drain_buffer(buf: ConsoleFrameBuffer, expected: int, timeout_s: float = 1.0):
    deadline = time.monotonic() + timeout_s
    while len(buf.list_entries()) < expected and time.monotonic() < deadline:
        time.sleep(0.02)
    return buf.list_entries()


def test_dispatcher_appends_parsed_frame_with_crc_ok():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = ConsoleFrameBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()

    frame = build_frame(0x42, b"\xAA\xBB")
    q.put(frame)

    entries = _drain_buffer(buf, expected=1)
    dispatcher.stop()

    assert len(entries) == 1
    entry = entries[0]
    assert entry.direction == "RX"
    assert entry.opcode == 0x42
    assert entry.raw_bytes == frame.hex().upper()
    assert entry.parsed_data == "DATA=AABB CRC=OK"


def test_dispatcher_marks_crc_mismatch():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = ConsoleFrameBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()

    frame = bytearray(build_frame(0x10, b"\x01\x02"))
    # Flip a payload byte after CRC so length still matches but CRC does not.
    payload_offset = 1 + 1 + 2
    frame[payload_offset] ^= 0xFF
    q.put(bytes(frame))

    entries = _drain_buffer(buf, expected=1)
    dispatcher.stop()

    assert len(entries) == 1
    assert entries[0].opcode == 0x10
    assert "CRC=MISMATCH" in entries[0].parsed_data


def test_dispatcher_labels_unparseable_frame():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = ConsoleFrameBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()

    q.put(b"\x00")  # too short after COBS decode, parse_frame returns None

    entries = _drain_buffer(buf, expected=1)
    dispatcher.stop()

    assert len(entries) == 1
    assert entries[0].opcode == 0
    assert entries[0].parsed_data == "UNPARSED"


def test_dispatcher_stop_is_idempotent():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = ConsoleFrameBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()
    dispatcher.stop()
    dispatcher.stop()
