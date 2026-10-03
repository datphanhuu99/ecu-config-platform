from pydantic import BaseModel, Field
from typing import Literal, Optional, List, Dict, Union, Any
from datetime import datetime
from uuid import UUID

from app.schemas.common import ActionResponse


class EcuSendResponse(ActionResponse):
    frame_hex: str


class EcuConnectRequest(BaseModel):
    port: str
    baudrate: int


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


class EcuPayloadSendRequest(BaseModel):
    payload: Dict[str, Union[str, int]] = Field(default_factory=dict)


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

