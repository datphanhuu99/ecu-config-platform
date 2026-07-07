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

    def compose(self):
        with Horizontal(classes="field-input-row"):
            yield Label(f"{self.field_name}: ", classes="field-label")
            if 'enum' in self.field_def:
                options = [(str(v), str(v)) for v in self.field_def['enum'].values()]
                option_values = [value for _, value in options]
                initial_value = self.initial_value
                if initial_value is not None and str(initial_value) not in option_values:
                    initial_value = self.value_mapper.map_value(initial_value, self.field_def)
                yield Select(options, value=coerce_select_value(initial_value, option_values), allow_blank=True)
            elif 'map' in self.field_def:
                map_name = self.field_def['map']
                mapping = self.value_mapper.loader.get_map(map_name)
                options = [(str(v), str(v)) for v in mapping.values()]
                option_values = [value for _, value in options]
                initial_value = self.initial_value
                if initial_value is not None and str(initial_value) not in option_values:
                    initial_value = self.value_mapper.map_value(initial_value, self.field_def)
                yield Select(options, value=coerce_select_value(initial_value, option_values), allow_blank=True)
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
