SCALAR_TYPE_FORMATS = {
    "uint8": ("B", 1),
    "int8": ("b", 1),
    "uint16": ("H", 2),
    "int16": ("h", 2),
    "uint32": ("I", 4),
    "int32": ("i", 4),
    "float": ("f", 4),
}

SPECIAL_FIELD_TYPES = {"bytes", "array"}

FIELD_TYPES = tuple(SCALAR_TYPE_FORMATS.keys()) + tuple(sorted(SPECIAL_FIELD_TYPES))


def get_scalar_format(type_name: str):
    try:
        return SCALAR_TYPE_FORMATS[type_name]
    except KeyError as exc:
        raise ValueError(f"Unsupported field type '{type_name}'") from exc


def endian_prefix(endian: str) -> str:
    if endian == "little":
        return "<"
    if endian == "big":
        return ">"
    raise ValueError(f"Unsupported endian '{endian}'")
