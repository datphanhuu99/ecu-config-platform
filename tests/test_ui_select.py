import unittest

from textual.app import App
from textual.widgets import Select

from ui.select_utils import blank_select_value
from ui.widgets import FieldInput


class DummyLoader:
    def get_map(self, _name):
        return {}


class DummyValueMapper:
    loader = DummyLoader()

    def map_value(self, value, field_def):
        return field_def.get("enum", {}).get(value, value)


class SelectApp(App):
    def __init__(self, widget):
        super().__init__()
        self.widget = widget

    def compose(self):
        yield self.widget


class TestSelectHandling(unittest.IsolatedAsyncioTestCase):
    async def test_blank_select_mounts_without_none_value(self):
        app = SelectApp(Select([], value=blank_select_value(), allow_blank=True))

        async with app.run_test():
            select = app.query_one(Select)
            self.assertEqual(select.value, blank_select_value())

    async def test_enum_field_without_default_mounts_blank(self):
        field = {
            "name": "mode",
            "type": "uint8",
            "enum": {
                0: "sleep",
                1: "standby",
            },
        }
        app = SelectApp(FieldInput(field, DummyValueMapper()))

        async with app.run_test():
            field_input = app.query_one(FieldInput)
            self.assertIsNone(field_input.get_value())

    async def test_enum_field_uses_starred_default(self):
        field = {
            "name": "mode",
            "type": "uint8",
            "default": 1,
            "enum": {
                0: "sleep",
                1: "standby",
            },
        }
        app = SelectApp(FieldInput(field, DummyValueMapper()))

        async with app.run_test():
            select = app.query_one(Select)
            field_input = app.query_one(FieldInput)
            self.assertIn(("★ standby", "standby"), select._options)
            self.assertEqual(field_input.get_value(), "standby")

    async def test_enum_field_preserves_zero_initial_value(self):
        field = {
            "name": "mode",
            "type": "uint8",
            "default": 1,
            "enum": {
                0: "sleep",
                1: "standby",
            },
        }
        app = SelectApp(FieldInput(field, DummyValueMapper(), initial_value=0))

        async with app.run_test():
            field_input = app.query_one(FieldInput)
            self.assertEqual(field_input.get_value(), "sleep")
