import unittest

from ui.command_manager_screen import CommandManagerScreen


class TestCommandManagerScreen(unittest.TestCase):
    def test_enum_text_round_trips(self):
        screen = CommandManagerScreen()
        enum_map = {0: "ECU", 1: "GET", 0x20: "CONFIG_IMU"}

        text = screen._format_enum(enum_map)

        self.assertEqual(screen._parse_enum(text), enum_map)

    def test_enum_text_accepts_colon_and_hex(self):
        screen = CommandManagerScreen()

        self.assertEqual(
            screen._parse_enum("0x00: ECU, 0x02=SET"),
            {0: "ECU", 2: "SET"},
        )

    def test_enum_text_requires_key_value_separator(self):
        screen = CommandManagerScreen()

        with self.assertRaisesRegex(ValueError, "must use raw=LABEL"):
            screen._parse_enum("ECU")
