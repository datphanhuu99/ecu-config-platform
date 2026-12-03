import pytest

from app.ecu_traffic.codec.frame_builder import build_frame
from app.ecu_traffic.codec.free_text import decode_free_text, encode_free_text


@pytest.mark.parametrize(
    "raw_text,expected",
    [
        ("AT", b"AT\r\n"),
        ("AT\r\n", b"AT\r\n"),
        ("AT\n", b"AT\r\n"),
        ("AT\r", b"AT\r\n"),
        ("temp=25.4 C", b"temp=25.4 C\r\n"),
        ("Xin chào", "Xin chào\r\n".encode("utf-8")),
    ],
)
def test_encode_free_text_normalizes_single_crlf(raw_text, expected):
    assert encode_free_text(raw_text) == expected


@pytest.mark.parametrize(
    "frame,expected",
    [
        (b"OK\r\n", "OK"),
        (b"\r\nOK\r\n", "OK"),
        (b"temp=25.4\t[OK]\r\n", "temp=25.4\t[OK]"),
        ("Xin chào\r\n".encode("utf-8"), "Xin chào"),
    ],
)
def test_decode_free_text_returns_decoded_line(frame, expected):
    assert decode_free_text(frame) == expected


@pytest.mark.parametrize(
    "frame",
    [
        b"OK",
        b"OK\n",
        b"\r\n",
        b"\r\n\r\n",
        b"\x06\x10\r\n",
        b"\xFF\xFE\r\n",
        build_frame(0x10, b"\x01\x02"),
    ],
)
def test_decode_free_text_rejects_non_text_or_unterminated_frames(frame):
    assert decode_free_text(frame) is None
