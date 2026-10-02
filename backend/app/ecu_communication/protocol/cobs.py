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


def decode(data: bytes) -> bytes:
    """Inverse of encode(). Accepts the stream with or without its trailing 0x00 delimiter."""
    if data.endswith(b'\x00'):
        data = data[:-1]
    if not data:
        return b''

    decoded = bytearray()
    idx = 0
    total = len(data)

    while idx < total:
        code = data[idx]
        if code == 0:
            raise ValueError('Invalid COBS stream: zero code byte')

        idx += 1
        block_end = idx + code - 1
        if block_end > total:
            raise ValueError('Invalid COBS stream: block overruns the buffer')

        decoded.extend(data[idx:block_end])
        idx = block_end

        # A block shorter than 0xFF stood for a zero byte in the original data,
        # except for the very last block which just ends the stream.
        if code != 0xFF and idx < total:
            decoded.append(0x00)

    return bytes(decoded)
