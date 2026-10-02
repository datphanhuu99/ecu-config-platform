#!/usr/bin/env python3
"""
Unit Tests for ECU Simulator & Protocol Codec
---------------------------------------------
Kiểm tra tính đúng đắn của:
- Thuật toán mã hóa/giải mã COBS
- Tính toán CRC16/CCITT-FALSE
- Đóng gói frame (build_frame)
- Phân tích payload hex và command ID
- Tương thích ngược với bộ giải mã `parse_frame` của Backend
"""

import os
import sys
import unittest

# Đảm bảo import được cả ecu_simulator và backend app
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
sys.path.insert(0, CURRENT_DIR)
sys.path.insert(0, os.path.join(PROJECT_ROOT, "backend"))

from ecu_simulator import (
    cobs_encode,
    cobs_decode,
    calc_crc16_ccitt_false,
    build_frame,
    parse_hex_payload,
    parse_cmd_id,
)

try:
    from app.ecu_communication.protocol.frame_parser import parse_frame as backend_parse_frame
    BACKEND_AVAILABLE = True
except ImportError:
    BACKEND_AVAILABLE = False


class TestEcuSimulatorCodec(unittest.TestCase):

    def test_cobs_roundtrip(self):
        """Kiểm tra mã hóa và giải mã COBS qua lại không làm biến đổi dữ liệu."""
        test_payloads = [
            b"",
            b"\x01",
            b"\x00",
            b"\x01\x02\x03",
            b"\x00\x00\x00",
            b"\x01\x00\x02",
            bytes(range(256)),
            b"\x01" * 300,
        ]
        for payload in test_payloads:
            encoded = cobs_encode(payload)
            # Frame mã hóa luôn phải kết thúc bằng byte delimiter 0x00
            self.assertTrue(encoded.endswith(b"\x00"))
            # Byte 0x00 chỉ được xuất hiện duy nhất ở cuối frame
            self.assertEqual(encoded[:-1].count(0x00), 0)
            # Decode phải trả về đúng dữ liệu gốc
            decoded = cobs_decode(encoded)
            self.assertEqual(decoded, payload)

    def test_crc16_calculation(self):
        """Kiểm tra tính toán CRC16 CCITT FALSE."""
        # Vector chuẩn: b"123456789" -> 0x29B1
        crc = calc_crc16_ccitt_false(b"123456789")
        self.assertEqual(crc, 0x29B1)

    def test_build_frame_structure(self):
        """Kiểm tra cấu trúc frame được đóng gói."""
        cmd = 0x01
        data = b"\x0D\xAC"
        frame = build_frame(cmd, data)

        self.assertTrue(frame.endswith(b"\x00"))

        # Decode COBS để kiểm tra nội dung
        raw = cobs_decode(frame)
        self.assertGreaterEqual(len(raw), 5)

        decoded_cmd = raw[0]
        decoded_len = int.from_bytes(raw[1:3], byteorder="big")
        decoded_data = raw[3:-2]
        decoded_crc = int.from_bytes(raw[-2:], byteorder="big")

        self.assertEqual(decoded_cmd, cmd)
        self.assertEqual(decoded_len, len(data))
        self.assertEqual(decoded_data, data)

        # Kiểm tra CRC
        computed_crc = calc_crc16_ccitt_false(raw[:-2])
        self.assertEqual(decoded_crc, computed_crc)

    def test_build_frame_invalid_cmd(self):
        """Kiểm tra báo lỗi khi CMD nằm ngoài khoảng 0-255."""
        with self.assertRaises(ValueError):
            build_frame(-1, b"")
        with self.assertRaises(ValueError):
            build_frame(256, b"")

    def test_parse_hex_payload(self):
        """Kiểm tra chuyển đổi chuỗi Hex thành bytes."""
        self.assertEqual(parse_hex_payload(""), b"")
        self.assertEqual(parse_hex_payload("0DAC"), bytes.fromhex("0DAC"))
        self.assertEqual(parse_hex_payload("0D AC"), bytes.fromhex("0DAC"))
        self.assertEqual(parse_hex_payload("0x0D, 0xAC"), bytes.fromhex("0DAC"))
        self.assertEqual(parse_hex_payload("0x0DAC"), bytes.fromhex("0DAC"))
        self.assertEqual(parse_hex_payload("1"), bytes.fromhex("01"))
        self.assertEqual(parse_hex_payload("01 02 03"), bytes.fromhex("010203"))

    def test_parse_cmd_id(self):
        """Kiểm tra phân tích Command ID từ chuỗi."""
        self.assertEqual(parse_cmd_id("1"), 1)
        self.assertEqual(parse_cmd_id("0x01"), 1)
        self.assertEqual(parse_cmd_id("0x1A"), 26)
        self.assertEqual(parse_cmd_id("1A"), 26)
        self.assertEqual(parse_cmd_id("255"), 255)
        self.assertEqual(parse_cmd_id("0xFF"), 255)

        with self.assertRaises(ValueError):
            parse_cmd_id("-5")
        with self.assertRaises(ValueError):
            parse_cmd_id("256")
        with self.assertRaises(ValueError):
            parse_cmd_id("xyz")

    def test_backend_parser_compatibility(self):
        """Kiểm tra frame do simulator đóng gói được Backend parse_frame giải mã 100% chính xác."""
        if not BACKEND_AVAILABLE:
            self.skipTest("Backend frame_parser module not found in path")

        test_cases = [
            (0x01, b"\x0D\xAC"),
            (0xAA, b"\x0B\x80\x55\x01"),
            (0x06, b"\x00"),
            (0x05, b""),
            (0xFF, bytes(range(50))),
        ]

        for cmd, data in test_cases:
            frame = build_frame(cmd, data)
            parsed = backend_parse_frame(frame)
            self.assertIsNotNone(parsed, f"Backend không parse được frame của cmd 0x{cmd:02X}")
            self.assertEqual(parsed.cmd, cmd)
            self.assertEqual(parsed.data, data)
            self.assertTrue(parsed.crc_ok)


if __name__ == "__main__":
    unittest.main()
