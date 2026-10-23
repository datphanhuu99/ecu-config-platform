import pytest

from app.ecu_communication.codec.checksum import calc_crc16_ccitt_false
from app.ecu_communication.codec.cobs import decode as cobs_decode, encode as cobs_encode
from app.ecu_communication.codec.frame_builder import build_frame
from app.ecu_communication.codec.frame_parser import parse_frame


def _bitwise_crc16_ccitt_false(data: bytes | bytearray) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return crc


def test_crc16_ccitt_false_standard_vectors():
    assert calc_crc16_ccitt_false(b"") == 0xFFFF
    assert calc_crc16_ccitt_false(b"123456789") == 0x29B1


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"\x00",
        b"\xff",
        bytes(range(256)),
        b"\xa5\x5a" * 512,
        bytearray(b"\x01\x02\x03\x04"),
    ],
)
def test_crc16_ccitt_false_matches_bitwise_reference(payload):
    assert calc_crc16_ccitt_false(payload) == _bitwise_crc16_ccitt_false(payload)


def test_crc16_ccitt_false_matches_bitwise_for_every_single_byte():
    for value in range(256):
        sample = bytes([value])
        assert calc_crc16_ccitt_false(sample) == _bitwise_crc16_ccitt_false(sample)


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"\x01",
        b"\x00",
        b"\x01\x00\x02",
        b"\x00\x00\x00",
        bytes(range(256)),
        b"\x01" * 300,
    ],
)
def test_cobs_decode_reverses_encode(payload):
    assert cobs_decode(cobs_encode(payload)) == payload


def test_cobs_decode_rejects_zero_code_byte():
    with pytest.raises(ValueError):
        cobs_decode(b"\x00\x01\x00")


def test_cobs_decode_rejects_block_overrunning_buffer():
    with pytest.raises(ValueError):
        cobs_decode(b"\x09\x01\x00")


def test_parse_frame_reverses_build_frame():
    frame = build_frame(0x2A, b"\x01\x02\x03")

    parsed = parse_frame(frame)

    assert parsed is not None
    assert parsed.cmd == 0x2A
    assert parsed.data == b"\x01\x02\x03"
    assert parsed.crc_ok is True
    assert parsed.raw_cmd == b"\x2A\x01\x02\x03"


def test_parse_frame_handles_empty_data():
    parsed = parse_frame(build_frame(0x05, b""))

    assert parsed is not None
    assert parsed.cmd == 0x05
    assert parsed.data == b""
    assert parsed.crc_ok is True


def test_parse_frame_flags_bad_crc():
    raw = bytearray(cobs_decode(build_frame(0x2A, b"\x01\x02\x03")))
    raw[-1] ^= 0xFF  # corrupt the CRC without touching the length field

    parsed = parse_frame(cobs_encode(bytes(raw)))

    assert parsed is not None
    assert parsed.crc_ok is False


def test_parse_frame_returns_none_for_truncated_frame():
    assert parse_frame(build_frame(0x01, b"")[:3]) is None


def test_parse_frame_returns_none_for_garbage():
    assert parse_frame(b"\x00\x00\x00") is None
