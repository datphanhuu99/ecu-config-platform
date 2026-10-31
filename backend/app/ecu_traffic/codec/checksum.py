_CRC16_POLY = 0x1021
_CRC16_INIT = 0xFFFF
_CRC16_MASK = 0xFFFF


def _build_crc16_ccitt_false_table() -> tuple[int, ...]:
    table: list[int] = []
    for byte in range(256):
        crc = byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ _CRC16_POLY) & _CRC16_MASK
            else:
                crc = (crc << 1) & _CRC16_MASK
        table.append(crc)
    return tuple(table)


_CRC16_CCITT_FALSE_TABLE: tuple[int, ...] = _build_crc16_ccitt_false_table()


def calc_crc16_ccitt_false(data: bytes | bytearray | memoryview) -> int:
    crc = _CRC16_INIT
    table = _CRC16_CCITT_FALSE_TABLE
    for byte in data:
        crc = ((crc << 8) & _CRC16_MASK) ^ table[((crc >> 8) ^ byte) & 0xFF]
    return crc
