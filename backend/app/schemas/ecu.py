from pydantic import BaseModel, Field
from typing import Literal, Optional, List, Dict, Union
from datetime import datetime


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


class EcuLogEntry(BaseModel):
    id: int
    direction: Literal["TX", "RX"]
    opcode: int
    raw_bytes: str
    parsed_data: Optional[str] = None
    timestamp: datetime
