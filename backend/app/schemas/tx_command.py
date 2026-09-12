from pydantic import BaseModel, Field
from typing import List, Optional
from app.models.tx_command import TxPayloadType


# ==========================================
# TxPayloadOption schemas
# ==========================================
class TxPayloadOptionCreate(BaseModel):
    id: Optional[int] = Field(default=None, description="Optional ID for updating existing option")
    name: str = Field(..., description="Display name for the UI")
    value: str = Field(..., description="Actual value to be parsed and sent (e.g. '125000' or '1')")


class TxPayloadOptionRead(BaseModel):
    id: int
    name: str
    value: str
    payload_id: int


# ==========================================
# TxPayload schemas
# ==========================================
class TxPayloadCreate(BaseModel):
    id: Optional[int] = Field(default=None, description="Optional ID for updating existing payload")
    name: str
    size: int = Field(..., gt=0, description="Size in bytes")
    description: Optional[str] = None
    type: TxPayloadType
    value: Optional[str] = None
    options: List[TxPayloadOptionCreate] = []


class TxPayloadRead(BaseModel):
    id: int
    name: str
    sequence: int
    size: int
    description: Optional[str] = None
    type: TxPayloadType
    value: Optional[str] = None
    tx_command_id: int


class TxPayloadReadWithOptions(TxPayloadRead):
    options: List[TxPayloadOptionRead] = []


# ==========================================
# TxCommand schemas
# ==========================================
class TxCommandCreate(BaseModel):
    opcode: int = Field(..., ge=0, le=255, description="Opcode byte (0-255 / 0x00-0xFF)")
    name: str
    description: Optional[str] = None


class TxCommandCreateWithPayloads(TxCommandCreate):
    payloads: List[TxPayloadCreate] = []


class TxCommandRead(BaseModel):
    id: int
    opcode: int
    name: str
    description: Optional[str] = None


class TxCommandReadWithPayloads(TxCommandRead):
    payloads: List[TxPayloadReadWithOptions] = []
