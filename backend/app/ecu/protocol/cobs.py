def encode(data: bytes) -> bytes:
    """COBS encoding algorithm. Appends 0x00 at the end as frame delimiter."""
    encoded = bytearray()
    encoded.append(0x00) # Placeholder for first code
    code_idx = 0
    code = 1
    
    for byte in data:
        if byte == 0:
            encoded[code_idx] = code
            encoded.append(0x00)
            code_idx = len(encoded) - 1
            code = 1
        else:
            encoded.append(byte)
            code += 1
            if code == 0xFF:
                encoded[code_idx] = code
                encoded.append(0x00)
                code_idx = len(encoded) - 1
                code = 1
                
    encoded[code_idx] = code
    encoded.append(0x00) # Delimiter
    return bytes(encoded)
