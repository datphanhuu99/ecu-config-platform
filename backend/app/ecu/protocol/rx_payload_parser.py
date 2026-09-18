import logging
from typing import Any, Dict
from app.models.rx_command import RxCommand

logger = logging.getLogger(__name__)


def parse_rx_payload(data: bytes, schema: RxCommand) -> Dict[str, Any]:
    """
    Parse incoming raw payload bytes based on an RxCommand schema using Big-Endian.
    """
    offset = 0
    result: Dict[str, Any] = {}
    sorted_payloads = sorted(schema.payloads, key=lambda p: p.sequence)

    for payload in sorted_payloads:
        p_type = payload.type.upper() if payload.type else "INPUT"

        if p_type == "INPUT":
            field_size = payload.size if payload.size is not None else 1
            if offset + field_size > len(data):
                result[payload.name] = None
                result["_error"] = f"Unexpected end of data while reading payload '{payload.name}'"
                break

            chunk = data[offset : offset + field_size]
            val = int.from_bytes(chunk, byteorder="big")
            result[payload.name] = val
            offset += field_size

        elif p_type == "SELECT":
            sel_dict: Dict[str, Any] = {}
            for opt in payload.options:
                opt_size = opt.size if opt.size is not None else 1
                if offset + opt_size > len(data):
                    sel_dict[opt.name] = None
                    result["_error"] = f"Unexpected end of data while reading option '{opt.name}'"
                    break

                chunk = data[offset : offset + opt_size]
                val = int.from_bytes(chunk, byteorder="big")

                if not opt.bits:
                    sel_dict[opt.name] = val
                else:
                    bits_dict: Dict[str, int] = {}
                    for bit in opt.bits:
                        mask = (1 << bit.length) - 1
                        bit_val = (val >> bit.start_bit) & mask
                        bits_dict[bit.name] = bit_val
                    sel_dict[opt.name] = bits_dict

                offset += opt_size

            result[payload.name] = sel_dict

    return result
