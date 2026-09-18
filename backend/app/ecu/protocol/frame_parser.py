from dataclasses import dataclass
from typing import Optional

from .checksum import calc_crc16_ccitt_false
from .cobs import decode as cobs_decode

# CMD(1) + Length(2) + CRC16(2) — the smallest frame carries no data at all.
MIN_FRAME_SIZE = 5


@dataclass(frozen=True)
class ParsedFrame:
    cmd: int
    data: bytes
    crc_ok: bool
    raw_cmd: bytes


def parse_frame(encoded: bytes) -> Optional[ParsedFrame]:
    """
    Inverse of build_frame: COBS decode -> CMD(1) + Length(2) + Data(n) + CRC16(2).

    Returns None when the bytes are not a readable frame, so a noisy line never
    raises into the caller. The ECU response protocol is not specified yet, so
    this assumes the reply reuses the request framing — check `crc_ok` before
    trusting anything parsed out of it.
    """
    try:
        raw = cobs_decode(encoded)
    except ValueError:
        return None

    if len(raw) < MIN_FRAME_SIZE:
        return None

    declared_length = int.from_bytes(raw[1:3], byteorder='big')
    data = raw[3:-2]
    if len(data) != declared_length:
        return None

    body = raw[:-2]
    received_crc = int.from_bytes(raw[-2:], byteorder='big')

    return ParsedFrame(
        cmd=raw[0],
        data=data,
        crc_ok=calc_crc16_ccitt_false(body) == received_crc,
        raw_cmd=body,
    )
