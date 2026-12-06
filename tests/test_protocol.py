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

        self.assertNotIn("enum", bitmap_field)
        self.assertIn("F4 USB power bitmap", bitmap_field["description"])
        self.assertEqual(Packer().pack(command, {"op": 2, "param_id": 1, "desired_bitmap": 31}), b"\x02\x01\x1F")

    def test_f4_restart_target_options_pack_as_big_endian_mask(self):
        loader = FormatLoader("formats")
        loader.load_all()
        command = loader.get_command("F4_RESTART_EXEC")
        target_field = command["payload"][2]

        self.assertNotIn("enum", target_field)
        self.assertIn("CAN2 (256)", target_field["description"])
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

    def test_light_control_commands_pack_expected_vectors(self):
        loader = FormatLoader("formats")
        loader.load_all()
        packer = Packer()

        cmd_get = loader.get_command("LIGHT_CONTROL_GET")
        self.assertIsNotNone(cmd_get)
        self.assertEqual(packer.pack(cmd_get, {"op": 1, "param_id": 0}), bytes.fromhex("01 00"))

        cmd_set = loader.get_command("LIGHT_CONTROL_SET")
        self.assertIsNotNone(cmd_set)
        self.assertEqual(
            packer.pack(cmd_set, {"op": 2, "param_id": 0, "mask": 0x0101}),
            bytes.fromhex("02 00 01 01"),
        )

    def test_light_control_responses_parse_expected_variants(self):
        loader = FormatLoader("formats")
        loader.load_all()
        parser = Parser()

        # Success response (5 bytes: op=0x81, param=0x00, status=0x00, mask=0x0101)
        resp_ok_raw = bytes.fromhex("81 00 00 01 01")
        variant_ok = loader.get_rx_message(13, payload_len=len(resp_ok_raw), payload=resp_ok_raw)
        self.assertEqual(variant_ok["name"], "RESP_LIGHT_CONTROL")
        self.assertEqual(
            parser.parse(variant_ok, resp_ok_raw),
            {"response_op": 129, "param_id": 0, "status": 0, "commanded_mask": 0x0101},
        )

        # Timeout detail error response (4 bytes: op=0x82, param=0x00, status=0x04, detail=0x02 TIMEOUT)
        resp_detail_raw = bytes.fromhex("82 00 04 02")
        variant_detail = loader.get_rx_message(13, payload_len=len(resp_detail_raw), payload=resp_detail_raw)
        self.assertEqual(variant_detail["name"], "RESP_LIGHT_CONTROL_DETAIL")
        self.assertEqual(
            parser.parse(variant_detail, resp_detail_raw),
            {"response_op": 130, "param_id": 0, "status": 4, "error_detail": 2},
        )

        # BUSY error response (3 bytes: op=0x82, param=0x00, status=0x07 BUSY)
        resp_err_raw = bytes.fromhex("82 00 07")
        variant_err = loader.get_rx_message(13, payload_len=len(resp_err_raw), payload=resp_err_raw)
        self.assertEqual(variant_err["name"], "RESP_LIGHT_CONTROL_ERROR")
        self.assertEqual(
            parser.parse(variant_err, resp_err_raw),
            {"response_op": 130, "param_id": 0, "status": 7},
        )



class TestFocNodeProtocol(unittest.TestCase):
    def setUp(self):
        self.loader = FormatLoader("formats")
        self.loader.load_all()

    def pack(self, name, values):
        return Packer().pack(self.loader.get_command(name), values)

    def test_foc_node_commands_pack_f4_cli_vectors(self):
        self.assertEqual(self.pack("FOC_NODE_SYSTEM_GET", {"op": 1, "param_id": 0}), bytes.fromhex("01 00"))
        self.assertEqual(
            self.pack("FOC_NODE_SYSTEM_ENABLE", {"op": 2, "param_id": 0, "enable": 1}), bytes.fromhex("02 00 01")
        )
        self.assertEqual(self.pack("FOC_NODE_GET", {"op": 1, "param_id": 3}), bytes.fromhex("01 03"))
        self.assertEqual(
            self.pack(
                "FOC_NODE_SPEED_RUN",
                {"op": 3, "param_id": 1, "action": 1, "target_rpm": -300, "ramp_rpm_per_s": 500, "limit_rpm": 3000},
            ),
            bytes.fromhex("03 01 01 FE D4 01 F4 0B B8"),
        )
        self.assertEqual(
            self.pack("FOC_NODE_STEER_MOVE", {"op": 3, "param_id": 4, "action": 1, "target_mdeg": -45000}),
            bytes.fromhex("03 04 01 FF FF 50 38"),
        )
        self.assertEqual(self.pack("FOC_NODE_STOP", {"op": 3, "param_id": 2, "action": 2}), bytes.fromhex("03 02 02"))
        self.assertEqual(self.pack("FOC_NODE_CONFIG_GET", {"op": 1, "param_id": 8}), bytes.fromhex("01 08"))
        self.assertEqual(
            self.pack("FOC_NODE_CONFIG_SET", {"op": 2, "param_id": 8, "configured_mask": 0x0F}),
            bytes.fromhex("02 08 0F"),
        )
        self.assertEqual(self.pack("FOC_NODE_ESTOP", {"op": 3, "param_id": 15}), bytes.fromhex("03 0F"))

    def parse(self, raw):
        variant = self.loader.get_rx_message(14, payload_len=len(raw), payload=raw)
        return variant["name"], Parser().parse(variant, raw)

    def test_foc_node_responses_select_and_parse(self):
        system = bytes.fromhex("81 00 00") + bytes([1, 0, 0x0F, 0x03, 0, 7]) + bytes.fromhex(
            "12 34 01 02 00 01 00 02 00 03 00 04 00 05 00 06"
        )
        name, fields = self.parse(system)
        self.assertEqual(name, "RESP_FOC_NODE_SYSTEM")
        self.assertEqual(fields["session_nonce"], 0x1234)
        self.assertEqual(fields["last_stop_cause"], 1)
        self.assertEqual(fields["rx_invalid_count"], 6)

        node = bytearray(54)
        node[0:3] = bytes.fromhex("81 01 00")
        node[3] = 1
        node[10:14] = (-300).to_bytes(4, "big", signed=True)
        node[24:28] = (-250).to_bytes(4, "big", signed=True)
        node[30:32] = (-1200).to_bytes(2, "big", signed=True)
        node[32:34] = (24000).to_bytes(2, "big")
        node[51:53] = (9).to_bytes(2, "big")
        node[53] = 1
        name, fields = self.parse(bytes(node))
        self.assertEqual(name, "RESP_FOC_NODE_NODE")
        self.assertEqual(
            (fields["node_id"], fields["target"], fields["measured"], fields["iq_ma"], fields["vbus_mv"]),
            (1, -300, -250, -1200, 24000),
        )
        self.assertEqual(fields["reject_count"], 9)
        self.assertEqual(fields["owned"], 1)

        self.assertEqual(self.parse(bytes.fromhex("81 08 00 0F")), ("RESP_FOC_NODE_CONFIG",
                         {"response_op": 129, "param_id": 8, "status": 0, "configured_mask": 15}))
        self.assertEqual(self.parse(bytes.fromhex("82 01 08 05")), ("RESP_FOC_NODE_DEPENDENCY",
                         {"response_op": 130, "param_id": 1, "status": 8, "manager_error": 5}))
        self.assertEqual(self.parse(bytes.fromhex("81 0F 00"))[0], "RESP_FOC_NODE_ACK")
