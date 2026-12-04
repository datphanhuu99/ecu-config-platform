from pydantic import BaseModel, Field, field_validator
from typing import Literal, Optional, List, Dict, Union, Any
from datetime import datetime
from uuid import UUID

from app.ecu_traffic.codec.free_text import encode_free_text
from app.schemas.common import ActionResponse


class EcuSendResponse(ActionResponse):
    frame_hex: str


class EcuConnectRequest(BaseModel):
    port: str
    baudrate: int
    force: bool = False


class EcuStatusData(BaseModel):
    connected: bool
    port: Optional[str] = None
    baudrate: Optional[int] = None
    error_count: int
    last_updated: datetime


class EcuStatusResponse(BaseModel):
    success: bool
    status: EcuStatusData


class EcuPortsResponse(BaseModel):
    success: bool
    ports: List[str]
    busy_ports: List[str] = Field(default_factory=list)


class EcuPayloadSendRequest(BaseModel):
    payload: Dict[str, Union[str, int]] = Field(default_factory=dict)


# A whole wire frame (COBS overhead, CRC and delimiter included); the cap keeps
# a typo from flooding the UART.
RAW_COMMAND_MAX_BYTES = 256


class EcuRawSendRequest(BaseModel):
    """A complete wire frame as contiguous hex: COBS(CMD + DATA + CRC16), trailing 0x00 optional."""
    hex: str = Field(
        min_length=2,
        max_length=RAW_COMMAND_MAX_BYTES * 2,
        pattern=r"^(?:[0-9A-Fa-f]{2})+$",
    )


class EcuRawTextSendRequest(BaseModel):
    """Free-style console input: sent as UTF-8 bytes terminated by CRLF, no COBS framing or CRC16 added."""
    text: str = Field(min_length=1)

    @field_validator("text")
    @classmethod
    def _check_byte_length(cls, value: str) -> str:
        if len(encode_free_text(value)) > RAW_COMMAND_MAX_BYTES:
            raise ValueError(f"Max {RAW_COMMAND_MAX_BYTES} bytes (including CRLF).")
        return value


class ParsedDataEnvelope(BaseModel):
    success: bool
    command: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    message: Optional[str] = None
    raw_cmd_hex: Optional[str] = None


class EcuLogEntry(BaseModel):
    id: UUID
    direction: Literal["TX", "RX"]
    raw_frame_hex: str
    parsed_data: Optional[Union[ParsedDataEnvelope, Dict[str, Any], str]] = None
    timestamp: datetime

