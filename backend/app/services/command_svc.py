import struct
import string

from fastapi import HTTPException

from app.ecu.protocol import calculate_crc16
from app.models.domain import CustomCommandCreate
from app.schemas.payload import CommandFormRequest


class CommandService:
    @staticmethod
    def process_custom_command(payload: CommandFormRequest) -> CustomCommandCreate:
        hex_str = ""
        for v in payload.payload.values():
            if isinstance(v, dict):
                hex_str += v.get("value", "").replace(' ', '')
            else:
                hex_str += str(v).replace(' ', '')
                
        if not all(c in string.hexdigits for c in hex_str):
            raise HTTPException(status_code=400, detail="Invalid hex values in payload. Only 0-9 and A-F are allowed.")
            
        if len(hex_str) % 2 != 0:
            hex_str = '0' + hex_str
        
        if hex_str:
            data_bytes = bytes.fromhex(hex_str)
            compiled_hex = data_bytes.hex().upper()
        else:
            data_bytes = b""
            compiled_hex = ""
        
        length = len(data_bytes)
        header_bytes = struct.pack('>B H', payload.cmd, length)
        crc_input = header_bytes + data_bytes
        crc_val = calculate_crc16(crc_input)
        
        return CustomCommandCreate(
            name=payload.name,
            cmd=payload.cmd,
            data_hex=compiled_hex,
            payload=payload.payload,
            length=length,
            crc=crc_val,
            description=payload.description
        )
