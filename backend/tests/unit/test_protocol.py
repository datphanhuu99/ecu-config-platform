import pytest
from app.ecu.protocol import (
    build_frame,
    parse_frame,
    calculate_crc16,
    ProtocolError,
    CMD_GET_STATUS,
    CMD_ACK,
    CMD_STATUS_RESP,
    build_custom_frame,
    parse_custom_frame
)

def test_calculate_crc16():
    data = bytes([0xAA, 0x55, 0x03, 0x00, 0x00])
    crc = calculate_crc16(data)
    # Just checking it returns an integer and no exceptions are raised
    assert isinstance(crc, int)

def test_build_frame_no_data():
    frame = build_frame(CMD_GET_STATUS)
    assert len(frame) == 5
    assert frame[0:2] == b'\xAA\x55'
    assert frame[2] == CMD_GET_STATUS
    assert frame[2] == 0
    # Last 2 bytes are CRC

def test_build_frame_with_data():
    frame = build_frame(CMD_ACK, bytes([0x01]))
    assert len(frame) == 6
    assert frame[2] == 1 # len

def test_parse_frame_valid():
    frame = build_frame(CMD_STATUS_RESP, bytes([0x01, 0x02, 0x03, 0x04, 0x05]))
    cmd, payload = parse_frame(frame)
    assert cmd == CMD_STATUS_RESP
    assert len(payload) == 5

def test_parse_frame_invalid_header():
    invalid_frame = bytes([0xAA, 0xAA, 0x03, 0x00, 0x00, 0x00, 0x00])
    with pytest.raises(ProtocolError) as exc_info:
        parse_frame(invalid_frame)
    assert exc_info.value.code == "VALIDATION_ERROR"

def test_parse_frame_invalid_crc():
    # Valid frame format, but wrong CRC
    invalid_frame = bytes([0xAA, 0x55, 0x03, 0x00, 0x00, 0xFF, 0xFF])
    with pytest.raises(ProtocolError) as exc_info:
        parse_frame(invalid_frame)
    assert exc_info.value.code == "CHECKSUM_ERROR"

def test_build_custom_frame():
    # 0x01 (CMD) + 0x00 0x02 (LEN) + 0x0A 0x0B (DATA) + CRC (2 bytes) = 7 bytes total
    frame = build_custom_frame(0x01, bytes([0x0A, 0x0B]))
    assert len(frame) == 6
    assert frame[0] == 0x01
    assert frame[1] == 0x00
    assert frame[2] == 0x02
    assert frame[2] == 0x0A
    assert frame[4] == 0x0B

def test_parse_custom_frame_valid():
    frame = build_custom_frame(0x02, bytes([0xFF]))
    cmd, payload = parse_custom_frame(frame)
    assert cmd == 0x02
    assert payload == bytes([0xFF])

def test_parse_custom_frame_invalid_crc():
    # 0x01 (CMD) + 0x00 0x02 (LEN) + 0x0A 0x0B (DATA) + CRC (wrong)
    invalid_frame = bytes([0x01, 0x00, 0x02, 0x0A, 0x0B, 0xFF, 0xFF])
    with pytest.raises(ProtocolError) as exc_info:
        parse_custom_frame(invalid_frame)
    assert exc_info.value.code == "CHECKSUM_ERROR"
