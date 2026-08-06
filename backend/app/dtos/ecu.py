from pydantic import BaseModel
from typing import Optional, List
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
