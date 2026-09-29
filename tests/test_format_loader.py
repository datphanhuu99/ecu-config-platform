import os
import tempfile
import unittest

import yaml

from protocol.format_loader import FormatLoader


class TestFormatLoader(unittest.TestCase):
    def test_save_all_preserves_rx_variants_for_same_msg_id(self):
        with tempfile.TemporaryDirectory() as formats_dir:
            with open(os.path.join(formats_dir, "maps.yaml"), "w") as file:
                yaml.safe_dump({}, file)
            with open(os.path.join(formats_dir, "commands.yaml"), "w") as file:
                yaml.safe_dump([], file)
            with open(os.path.join(formats_dir, "rx_messages.yaml"), "w") as file:
                yaml.safe_dump(
                    [
                        {
                            "name": "RESP_IMU_RAW_STREAM",
                            "msg_id": 12,
                            "direction": "rx",
                            "payload_len": 4,
                            "payload": [{"name": "status", "type": "uint8"}],
                        },
                        {
                            "name": "STREAM_IMU_DATA",
                            "msg_id": 12,
                            "direction": "rx",
                            "payload_len": 12,
                            "payload": [{"name": "accel_x", "type": "int16", "endian": "big"}],
                        },
                    ],
                    file,
                    sort_keys=False,
                )

            loader = FormatLoader(formats_dir)
            loader.load_all()
            loader.save_all()

            reloaded = FormatLoader(formats_dir)
            reloaded.load_all()
            names = [variant["name"] for variant in reloaded.rx_message_variants[12]]

        self.assertEqual(names, ["RESP_IMU_RAW_STREAM", "STREAM_IMU_DATA"])

    def test_rx_message_variant_selects_f4_power_parameter(self):
        with tempfile.TemporaryDirectory() as formats_dir:
            for filename, content in (
                ("maps.yaml", {}),
                ("commands.yaml", []),
                (
                    "rx_messages.yaml",
                    [
                        {"name": "F1_POWER", "msg_id": 3, "payload_len": 8,
                         "selector": {"response_op": 129, "param_id": 3}, "payload": []},
                        {"name": "F1_RESTART", "msg_id": 3, "payload_len": 8,
                         "selector": {"response_op": 129, "param_id": 4}, "payload": []},
                    ],
                ),
            ):
                with open(os.path.join(formats_dir, filename), "w") as file:
                    yaml.safe_dump(content, file)

            loader = FormatLoader(formats_dir)
            loader.load_all()

            self.assertEqual(loader.get_rx_message(3, 8, bytes([129, 3]))["name"], "F1_POWER")
            self.assertEqual(loader.get_rx_message(3, 8, bytes([129, 4]))["name"], "F1_RESTART")
