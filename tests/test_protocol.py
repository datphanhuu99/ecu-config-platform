import unittest
import struct

from protocol.packer import Packer
from protocol.parser import Parser
from protocol.format_loader import FormatLoader
from uart.cobs import cobs_decode, cobs_encode
from uart.crc import crc16_ccitt
from uart.frame_codec import FrameCodec


class TestProtocol(unittest.TestCase):
    def test_frame_codec_cobs_round_trip(self):
        codec = FrameCodec()
        payload = bytes([1, 2, 0, 3])  # OP | PARAM | DATA

        frame = codec.pack(5, payload)

        self.assertEqual(codec.unpack(frame), [(5, payload)])

    def test_frame_codec_uses_f4_cmd_op_param_data_layout(self):
        codec = FrameCodec()
        payload = bytes([0x01, 0x00])

        frame = codec.pack(0x00, payload)

        raw_without_crc = bytes.fromhex("00 01 00")
        self.assertEqual(
            cobs_decode(frame[1:]),
            raw_without_crc + struct.pack(">H", crc16_ccitt(raw_without_crc)),
        )

    def test_frame_codec_rejects_invalid_f4_raw_frames(self):
        codec = FrameCodec()
        raw_without_crc = bytes.fromhex("03 02 01 1F")
        invalid_crc_frame = b"\x00" + cobs_encode(raw_without_crc + b"\x00\x00")

        self.assertEqual(codec.unpack(invalid_crc_frame), [])
        with self.assertRaisesRegex(ValueError, "128"):
            codec.pack(0x03, bytes(126))

    def test_packer_rejects_out_of_range_value(self):
        packer = Packer()
        command = {
            "payload": [
                {"name": "value", "type": "uint8"},
            ],
        }

        with self.assertRaisesRegex(ValueError, "Invalid value"):
            packer.pack(command, {"value": 300})

    def test_f4_power_bitmap_options_pack_as_one_byte(self):
        loader = FormatLoader("formats")
        loader.load_all()
        command = loader.get_command("F4_POWER_SET")
        bitmap_field = command["payload"][2]

        self.assertEqual(bitmap_field["enum"], {
            0: "ALL_OFF",
            1: "5V_USB",
            3: "5V_USB + USB_HUB",
            7: "5V_USB + USB_HUB + HUB2",
            11: "5V_USB + USB_HUB + HUB3",
            15: "5V_USB + USB_HUB + HUB2 + HUB3",
            19: "5V_USB + USB_HUB + HUB4",
            23: "5V_USB + USB_HUB + HUB2 + HUB4",
            27: "5V_USB + USB_HUB + HUB3 + HUB4",
            31: "ALL_ON",
        })
        self.assertEqual(Packer().pack(command, {"op": 2, "param_id": 1, "desired_bitmap": 31}), b"\x02\x01\x1F")

    def test_f4_restart_target_options_pack_as_big_endian_mask(self):
        loader = FormatLoader("formats")
        loader.load_all()
        command = loader.get_command("F4_RESTART_EXEC")
        target_field = command["payload"][2]

        self.assertEqual(target_field["enum"][0x0100], "CAN2")
        self.assertEqual(target_field["enum"][0x01FF], "ALL_TARGETS")
        self.assertEqual(
            Packer().pack(command, {"op": 3, "param_id": 2, "requested_bitmap": 0x0100}),
            bytes.fromhex("03 02 01 00"),
        )

    def test_f1_power_mask_description_documents_big_endian_bytes(self):
        loader = FormatLoader("formats")
        loader.load_all()
        mask_field = loader.get_command("F1_POWER_SET")["payload"][2]

        self.assertIn("DATA[0] bit0=STEERING1", mask_field["description"])
        self.assertIn("DATA[1] bit0=24V", mask_field["description"])
        self.assertEqual(
            Packer().pack(loader.get_command("F1_POWER_SET"), {"op": 2, "param_id": 3, "desired_mask": 0x0101}),
            bytes.fromhex("02 03 01 01"),
        )

    def test_packer_rejects_unknown_type(self):
        packer = Packer()
        command = {
            "payload": [
                {"name": "value", "type": "uint24"},
            ],
        }

        with self.assertRaisesRegex(ValueError, "Unsupported field type"):
            packer.pack(command, {"value": 7})

    def test_parser_reads_counted_array(self):
        parser = Parser()
        message = {
            "name": "RESP_ST_FAULT_LIST",
            "payload": [
                {"name": "count", "type": "uint8"},
                {
                    "name": "faults",
                    "type": "array",
                    "count_field": "count",
                    "fields": [
                        {"name": "fault_code", "type": "uint16", "endian": "little"},
                        {"name": "reserved0", "type": "uint16", "endian": "little"},
                        {"name": "boot_count", "type": "uint32", "endian": "little"},
                        {"name": "timestamp_ms", "type": "uint32", "endian": "little"},
                    ],
                },
            ],
        }
        payload = bytes([1]) + bytes.fromhex("010000000200000003000000")

        self.assertEqual(
            parser.parse(message, payload),
            {
                "count": 1,
                "faults": [
                    {
                        "fault_code": 1,
                        "reserved0": 0,
                        "boot_count": 2,
                        "timestamp_ms": 3,
                    }
                ],
            },
        )
