from .checksum import calc_crc16_ccitt_false
from .cobs import encode as cobs_encode

def build_frame(cmd: int, data: bytes) -> bytes:
    """
    Builds the frame: CMD(1) + Length(2) + Data(n) + CRC16(2) -> COBS encode (which includes the 0x00 delimiter)
    All multi-byte fields are Big-Endian.
    """
    length = len(data)

    if not (0 <= cmd <= 0xFF):
        raise ValueError('CMD must fit in 1 byte (0-255)')
    if length > 0xFFFF:
        raise ValueError('Data too long for 2-byte length field')

    frame = bytearray()

    # CMD (1 byte)
    frame.extend(cmd.to_bytes(1, byteorder='big'))

    # Length (2 bytes)
    frame.extend(length.to_bytes(2, byteorder='big'))

    # Data
    frame.extend(data)

    # CRC16/CCITT-FALSE (2 bytes)
    crc = calc_crc16_ccitt_false(frame)
    frame.extend(crc.to_bytes(2, byteorder='big'))

    # COBS encode
    return cobs_encode(bytes(frame))
