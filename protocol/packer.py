import struct
from protocol.type_registry import get_scalar_format, endian_prefix

class Packer:
    """
    Serializes a dictionary of field values into structured raw binary payloads
    according to specified command templates.
    """
    def pack(self, command_def: dict, values: dict) -> bytes:
        """
        Serialize input variables into binary byte sequences based on field rules.
        
        Args:
            command_def: Dictionary defining the template fields, types, and endianness.
            values: Key-value mapped parameters to pack.
            
        Returns:
            Packaged binary data payload.
        """
        payload_def = command_def.get('payload', [])
        packed_data = bytearray()
        
        for field in payload_def:
            name = field['name']
            type_str = field['type']
            endian = field.get('endian', 'little')
            
            if name not in values or values[name] is None:
                raise ValueError(f"Missing value for field '{name}'")

            value = values[name]

            if type_str == "bytes":
                expected_len = field.get("length")
                if expected_len is None:
                    raise ValueError(f"Bytes field '{name}' requires a length")
                if isinstance(value, str):
                    value = bytes.fromhex(value.replace(" ", ""))
                elif isinstance(value, list):
                    value = bytes(value)
                elif isinstance(value, bytearray):
                    value = bytes(value)
                if not isinstance(value, bytes):
                    raise ValueError(f"Bytes field '{name}' requires bytes, hex text, or a byte list")
                if len(value) != expected_len:
                    raise ValueError(
                        f"Bytes field '{name}' requires {expected_len} byte(s), got {len(value)}"
                    )
                packed_data.extend(value)
                continue

            if type_str == "array":
                raise ValueError(f"Array field '{name}' is not supported in TX payloads")

            fmt, _size = get_scalar_format(type_str)
            prefix = endian_prefix(endian)
            
            try:
                packed_data.extend(struct.pack(f"{prefix}{fmt}", value))
            except struct.error as exc:
                raise ValueError(
                    f"Invalid value {value!r} for field '{name}' with type '{type_str}'"
                ) from exc
                
        return bytes(packed_data)
