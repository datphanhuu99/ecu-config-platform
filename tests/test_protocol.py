import unittest

from protocol.packer import Packer
from protocol.parser import Parser
from uart.frame_codec import FrameCodec


class TestProtocol(unittest.TestCase):
    def test_frame_codec_cobs_round_trip(self):
        codec = FrameCodec()
        payload = bytes([1, 2, 0, 3])

        frame = codec.pack(5, payload)

        self.assertEqual(codec.unpack(frame), [(5, payload)])

    def test_packer_rejects_out_of_range_value(self):
        packer = Packer()
        command = {
            "payload": [
                {"name": "value", "type": "uint8"},
            ],
        }

        with self.assertRaisesRegex(ValueError, "Invalid value"):
            packer.pack(command, {"value": 300})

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
