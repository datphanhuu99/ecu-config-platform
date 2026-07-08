from textual.widgets import Static, Input, RichLog, Button, Select, Label
from textual.containers import Vertical, Horizontal
from ui.select_utils import blank_select_value, coerce_select_value

class FieldInput(Vertical):
    """A widget for a single payload field input."""
    def __init__(self, field_def, value_mapper, initial_value=None):
        super().__init__()
        self.field_def = field_def
        self.value_mapper = value_mapper
        self.field_name = field_def['name']
        self.initial_value = initial_value

    def _build_select(self, value_map):
        options = []
        option_values = []
        default_value = self.field_def.get("default")
        default_label = None

        for raw_value, label in value_map.items():
            label_text = str(label)
            if default_value is not None and raw_value == default_value:
                options.append((f"★ {label_text}", label_text))
                default_label = label_text
            else:
                options.append((label_text, label_text))
            option_values.append(label_text)

        initial_value = self.initial_value
        if initial_value is None and default_label is not None:
            initial_value = default_label
        elif initial_value is not None and str(initial_value) not in option_values:
            initial_value = self.value_mapper.map_value(initial_value, self.field_def)

        return Select(
            options,
            value=coerce_select_value(initial_value, option_values),
            allow_blank=True,
        )

    def compose(self):
        with Horizontal(classes="field-input-row"):
            yield Label(f"{self.field_name}: ", classes="field-label")
            if 'enum' in self.field_def:
                yield self._build_select(self.field_def['enum'])
            elif 'map' in self.field_def:
                map_name = self.field_def['map']
                mapping = self.value_mapper.loader.get_map(map_name)
                yield self._build_select(mapping)
            else:
                placeholder = self.field_def.get('description', f"Type: {self.field_def['type']}")
                yield Input(value=str(self.initial_value) if self.initial_value is not None else "", placeholder=placeholder)
        
        if 'description' in self.field_def and self.field_def['description']:
            yield Label(f"  └ {self.field_def['description']}", classes="field-desc")

    def get_value(self):
        widget = self.query_one(Select) if self.query(Select) else self.query_one(Input)
        if isinstance(widget, Select) and widget.value == blank_select_value():
            return None
        return widget.value
