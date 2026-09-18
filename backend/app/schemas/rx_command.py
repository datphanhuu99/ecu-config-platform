from typing import List, Optional
from pydantic import BaseModel, Field


# ==========================================
# RxPayloadOptionBit schemas
# ==========================================
class RxPayloadOptionBitCreate(BaseModel):
    id: Optional[int] = Field(default=None, description="Optional ID for updating existing bit")
    name: str = Field(..., description="Bitfield name (e.g., 'ENABLE', 'FAULT')")
    start_bit: int = Field(..., ge=0, description="0-based start bit position")
    length: int = Field(..., gt=0, description="Bit length (>= 1)")


class RxPayloadOptionBitRead(BaseModel):
    id: int
    name: str
    start_bit: int
    length: int
    option_id: int


# ==========================================
# RxPayloadOption schemas
# ==========================================
class RxPayloadOptionCreate(BaseModel):
    id: Optional[int] = Field(default=None, description="Optional ID for updating existing option")
    name: str = Field(..., description="Option group name")
    size: int = Field(..., gt=0, description="Size in bytes for this option")
    bits: List[RxPayloadOptionBitCreate] = Field(default=[], description="Sub-bit definitions")


class RxPayloadOptionRead(BaseModel):
    id: int
    name: str
    size: int
    rx_payload_id: int
    bits: List[RxPayloadOptionBitRead] = []


# ==========================================
# RxPayload schemas
# ==========================================
class RxPayloadCreate(BaseModel):
    id: Optional[int] = Field(default=None, description="Optional ID for updating existing payload")
    name: str
    sequence: Optional[int] = None
    type: str = Field(..., description="Payload type: 'INPUT' or 'SELECT'")
    size: Optional[int] = Field(default=None, gt=0, description="Size in bytes (required for INPUT)")
    description: Optional[str] = None
    options: List[RxPayloadOptionCreate] = Field(default=[], description="Options (required for SELECT)")


class RxPayloadRead(BaseModel):
    id: int
    name: str
    sequence: int
    type: str
    size: Optional[int] = None
    description: Optional[str] = None
    rx_command_id: int
    options: List[RxPayloadOptionRead] = []


# ==========================================
# RxCommand schemas
# ==========================================
class RxCommandCreate(BaseModel):
    opcode: int = Field(..., ge=0, le=255, description="Opcode byte (0-255 / 0x00-0xFF)")
    name: str
    description: Optional[str] = None
    payloads: List[RxPayloadCreate] = []


class RxCommandListItem(BaseModel):
    id: int
    opcode: int
    name: str
    description: Optional[str] = None


class RxCommandRead(BaseModel):
    id: int
    opcode: int
    name: str
    description: Optional[str] = None
    payloads: List[RxPayloadRead] = []
