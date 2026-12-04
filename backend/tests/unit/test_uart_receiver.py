import queue
import time

from app.core.config import settings
from app.ecu_traffic.codec.frame_builder import build_frame
from app.ecu_traffic.transport.uart_receiver import UartReceiver


class FakeSerial:
    """Byte-at-a-time stub matching pyserial.Serial.read(1) semantics."""

    def __init__(self, chunks):
        self._chunks = list(chunks)
        self.timeout = None

    @property
    def in_waiting(self):
        return sum(len(c) for c in self._chunks)

    def read(self, size):
        if not self._chunks:
            return b""
        return self._chunks.pop(0)


def _drain(q, expected, timeout_s=1.0):
    frames = []
    deadline = time.monotonic() + timeout_s
    while len(frames) < expected and time.monotonic() < deadline:
        try:
            frames.append(q.get(timeout=0.05))
        except queue.Empty:
            pass
    return frames


def test_reader_splits_stream_at_zero_delimiter():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    chunks = [b"\x01", b"\x02", b"\x00", b"\x03", b"\x00", b""]
    reader = UartReceiver(q)
    reader.start(FakeSerial(chunks))
    frames = _drain(q, expected=2)
    reader.stop()

    assert frames == [b"\x01\x02\x00", b"\x03\x00"]


def test_reader_drops_trailing_partial_frame_on_stop():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    # No terminator on the tail — must not surface as a frame.
    chunks = [b"\x01", b"\x02", b"\x03", b""]
    reader = UartReceiver(q)
    reader.start(FakeSerial(chunks))
    time.sleep(0.2)
    reader.stop()

    assert q.empty()


def test_reader_counts_drops_when_queue_full():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=1)
    chunks = [b"\x01", b"\x00", b"\x02", b"\x00", b"\x03", b"\x00", b""]
    reader = UartReceiver(q)
    reader.start(FakeSerial(chunks))
    time.sleep(0.3)
    reader.stop()

    # First frame fits; the rest are dropped because nobody consumed the queue.
    assert q.qsize() == 1
    assert reader.dropped_count >= 1


def test_reader_start_is_idempotent():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    reader = UartReceiver(q)
    reader.start(FakeSerial([b""]))
    reader.start(FakeSerial([b""]))
    reader.stop()


def test_reader_buffer_exceeds_max_len_resets():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    max_frame_len = settings.rx_max_frame_bytes
    # We feed max_frame_len + 50 bytes without delimiter.
    # Buffer should reset, increasing dropped_count, and no frame is yielded.
    chunks = [b"\x01" * (max_frame_len + 50), b"\x00"]
    reader = UartReceiver(q)
    reader.start(FakeSerial(chunks))
    time.sleep(0.2)
    reader.stop()

    assert reader.dropped_count >= 1


def test_reader_splits_crlf_free_text_lines():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    chunks = [b"OK\r\nREADY\r\n", b""]
    reader = UartReceiver(q)
    reader.start(FakeSerial(chunks))
    frames = _drain(q, expected=2)
    reader.stop()

    assert frames == [b"OK\r\n", b"READY\r\n"]


def test_reader_handles_mixed_cobs_and_free_text_stream():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    cobs_one = build_frame(0x55, b"\x03\xE8")
    cobs_two = build_frame(0x10, b"\x01\x02")
    chunks = [cobs_one + b"OK\r\n" + cobs_two, b""]
    reader = UartReceiver(q)
    reader.start(FakeSerial(chunks))
    frames = _drain(q, expected=3)
    reader.stop()

    assert frames == [cobs_one, b"OK\r\n", cobs_two]


def test_reader_does_not_split_cobs_frame_containing_crlf_bytes():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    # Payload contains 0x0D 0x0A literally inside a COBS frame.
    cobs_with_crlf_payload = build_frame(0x10, b"\x0D\x0A")
    # 12 non-zero bytes starting with opcode 0x0A -> COBS wire starts with 0x0D 0x0A.
    cobs_starting_with_crlf = build_frame(0x0A, bytes(range(1, 10)))
    assert cobs_starting_with_crlf.startswith(b"\r\n")

    chunks = [cobs_with_crlf_payload, cobs_starting_with_crlf, b""]
    reader = UartReceiver(q)
    reader.start(FakeSerial(chunks))
    frames = _drain(q, expected=2)
    reader.stop()

    assert frames == [cobs_with_crlf_payload, cobs_starting_with_crlf]


def test_reader_discards_idle_bare_crlf_before_next_cobs_frame():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    cobs_frame = build_frame(0x10, b"\x01\x02")
    chunks = [b"\r\n", b"", cobs_frame, b""]
    reader = UartReceiver(q)
    reader.start(FakeSerial(chunks))
    frames = _drain(q, expected=1)
    reader.stop()

    assert frames == [cobs_frame]


def test_reader_invokes_on_error_when_serial_disconnects():
    import serial as pyserial

    class _UnpluggedSerial:
        timeout = None
        in_waiting = 1

        def read(self, size):
            raise pyserial.SerialException("USB device unplugged")

    errors = []
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    reader = UartReceiver(q, on_error=errors.append)
    reader.start(_UnpluggedSerial())
    time.sleep(0.15)
    reader.stop()

    assert len(errors) == 1
    assert isinstance(errors[0], pyserial.SerialException)
