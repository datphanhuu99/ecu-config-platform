from textual.widgets import Select


def blank_select_value():
    """Return Textual's explicit blank sentinel for Select widgets."""
    return Select.NULL


def coerce_select_value(value, option_values):
    """Return a Select-safe value, or the blank sentinel when no option matches."""
    if value is None or value == "":
        return blank_select_value()

    value_str = str(value)
    if value_str in {str(option_value) for option_value in option_values}:
        return value_str

    return blank_select_value()
