import queue
import time

from app.ecu_traffic.streaming.log_buffer import LogBuffer
from app.ecu_traffic.dispatcher.rx_dispatcher import RxDispatcher
from app.ecu_traffic.codec.frame_builder import build_frame


def _drain_buffer(buf: LogBuffer, expected: int, timeout_s: float = 1.0):
    deadline = time.monotonic() + timeout_s
    while len(buf.list_entries()) < expected and time.monotonic() < deadline:
        time.sleep(0.02)
    return buf.list_entries()


def test_dispatcher_appends_parsed_frame_with_crc_ok():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = LogBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()

    frame = build_frame(0x42, b"\xAA\xBB")
    q.put(frame)

    entries = _drain_buffer(buf, expected=1)
    dispatcher.stop()

    assert len(entries) == 1
    entry = entries[0]
    assert entry.direction == "RX"
    assert entry.raw_frame_hex == frame.hex().upper()
    assert entry.parsed_data == {
        "success": False,
        "command": "Unknown (0x42)",
        "data": None,
        "message": "Command opcode 0x42 (66) is not defined.",
        "raw_cmd_hex": "42AABB",
    }


def test_dispatcher_marks_crc_mismatch():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = LogBuffer()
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
    assert entries[0].raw_frame_hex == bytes(frame).hex().upper()
    parsed = entries[0].parsed_data
    assert isinstance(parsed, dict)
    assert parsed["success"] is False
    assert parsed["command"] == "Unknown (0x10)"
    assert parsed["data"] is None
    assert "CRC16 checksum mismatch" in parsed["message"]


def test_dispatcher_labels_unparseable_frame():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = LogBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()

    q.put(b"\x00")  # too short after COBS decode, parse_frame returns None

    entries = _drain_buffer(buf, expected=1)
    dispatcher.stop()

    assert len(entries) == 1
    assert entries[0].raw_frame_hex == "00"
    assert entries[0].parsed_data == {
        "success": False,
        "command": "Unknown",
        "data": None,
        "message": "Malformed frame: unable to decode COBS delimiter or frame header.",
        "raw_cmd_hex": "00",
    }


def test_dispatcher_stop_is_idempotent():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = LogBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()
    dispatcher.stop()
    dispatcher.stop()


def test_dispatcher_parses_registered_rx_command():
    from app.models.rx_command import RxCommand, RxPayload
    from app.ecu_traffic.dispatcher.rx_registry import rx_registry

    rx_registry.clear()
    cmd = RxCommand(
        id=1,
        opcode=0x55,
        name="SpeedReport",
        payloads=[RxPayload(name="RPM", sequence=1, type="INPUT", size=2)],
    )
    rx_registry.sync_command(cmd)

    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = LogBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()

    # 1000 RPM = 0x03E8
    frame = build_frame(0x55, b"\x03\xE8")
    q.put(frame)

    entries = _drain_buffer(buf, expected=1)
    dispatcher.stop()
    rx_registry.clear()

    assert len(entries) == 1
    entry = entries[0]
    assert entry.raw_frame_hex == frame.hex().upper()
    assert isinstance(entry.parsed_data, dict)
    assert entry.parsed_data["success"] is True
    assert entry.parsed_data["command"] == "SpeedReport (0x55)"
    assert entry.parsed_data["data"]["RPM"] == 1000
    assert entry.parsed_data["message"] is None
    assert entry.parsed_data["raw_cmd_hex"] == "5503E8"


def test_dispatcher_warns_on_payload_length_mismatch():
    from app.models.rx_command import RxCommand, RxPayload
    from app.ecu_traffic.dispatcher.rx_registry import rx_registry

    rx_registry.clear()
    cmd = RxCommand(
        id=2,
        opcode=0x66,
        name="MotorData",
        payloads=[RxPayload(name="Speed", sequence=1, type="INPUT", size=4)],
    )
    rx_registry.sync_command(cmd)

    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = LogBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()

    # Only 2 bytes sent instead of 4
    frame = build_frame(0x66, b"\x01\x02")
    q.put(frame)

    entries = _drain_buffer(buf, expected=1)
    dispatcher.stop()
    rx_registry.clear()

    assert len(entries) == 1
    entry = entries[0]
    parsed = entry.parsed_data
    assert isinstance(parsed, dict)
    assert parsed["success"] is False
    assert parsed["command"] == "MotorData (0x66)"
    assert parsed["data"] is None
    assert "received data length (2 bytes) does not match configured length (4 bytes)" in parsed["message"]
    assert parsed["raw_cmd_hex"] == "660102"


def test_dispatcher_decodes_crlf_free_text_frame():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = LogBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()

    q.put(b"OK\r\n")

    entries = _drain_buffer(buf, expected=1)
    dispatcher.stop()

    assert len(entries) == 1
    entry = entries[0]
    assert entry.direction == "RX"
    assert entry.raw_frame_hex == b"OK\r\n".hex().upper()
    assert entry.parsed_data == {
        "success": True,
        "command": "FREE TEXT",
        "data": {"text": "OK"},
        "message": None,
        "raw_cmd_hex": b"OK\r\n".hex().upper(),
    }


def test_dispatcher_does_not_treat_binary_crlf_as_free_text():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    buf = LogBuffer()
    dispatcher = RxDispatcher(q, buf)
    dispatcher.start()

    q.put(b"\x01\x02\r\n")

    entries = _drain_buffer(buf, expected=1)
    dispatcher.stop()

    assert len(entries) == 1
    assert entries[0].parsed_data["success"] is False
    assert entries[0].parsed_data["command"] == "Unknown"
