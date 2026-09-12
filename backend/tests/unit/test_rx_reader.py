import queue
import time

import pytest

from app.ecu.transport.rx_reader import RxReader


class FakeSerial:
    """Byte-at-a-time stub matching pyserial.Serial.read(1) semantics."""

    def __init__(self, chunks):
        self._chunks = list(chunks)
        self.timeout = None

    def read(self, size):
        assert size == 1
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
    reader = RxReader(q)
    reader.start(FakeSerial(chunks))
    frames = _drain(q, expected=2)
    reader.stop()

    assert frames == [b"\x01\x02\x00", b"\x03\x00"]


def test_reader_drops_trailing_partial_frame_on_stop():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    # No terminator on the tail — must not surface as a frame.
    chunks = [b"\x01", b"\x02", b"\x03", b""]
    reader = RxReader(q)
    reader.start(FakeSerial(chunks))
    time.sleep(0.2)
    reader.stop()

    assert q.empty()


def test_reader_counts_drops_when_queue_full():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=1)
    chunks = [b"\x01", b"\x00", b"\x02", b"\x00", b"\x03", b"\x00", b""]
    reader = RxReader(q)
    reader.start(FakeSerial(chunks))
    time.sleep(0.3)
    reader.stop()

    # First frame fits; the rest are dropped because nobody consumed the queue.
    assert q.qsize() == 1
    assert reader.dropped_count >= 1


def test_reader_start_is_idempotent():
    q: "queue.Queue[bytes]" = queue.Queue(maxsize=10)
    reader = RxReader(q)
    reader.start(FakeSerial([b""]))
    reader.start(FakeSerial([b""]))
    reader.stop()
