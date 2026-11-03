from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
from uuid import UUID

from app.models.rx_command import RxPayloadType
from app.utils.tags import normalize_tags


# ==========================================
# RxPayloadOptionBit schemas
# ==========================================
class RxPayloadOptionBitCreate(BaseModel):
    id: Optional[UUID] = Field(default=None, description="Optional ID for updating existing bit")
    name: str = Field(..., description="Bitfield name (e.g., 'ENABLE', 'FAULT')")
    start_bit: int = Field(..., ge=0, description="0-based position of the single bit")


class RxPayloadOptionBitRead(BaseModel):
    id: UUID
    name: str
    start_bit: int
    option_id: UUID


# ==========================================
# RxPayloadOption schemas
# ==========================================
class RxPayloadOptionCreate(BaseModel):
    id: Optional[UUID] = Field(default=None, description="Optional ID for updating existing option")
    name: str = Field(..., description="Option group name")
    size: int = Field(..., gt=0, description="Size in bytes for this option")
    bits: List[RxPayloadOptionBitCreate] = Field(default=[], description="Sub-bit definitions")


class RxPayloadOptionRead(BaseModel):
    id: UUID
    name: str
    size: int
    rx_payload_id: UUID
    bits: List[RxPayloadOptionBitRead] = []


# ==========================================
# RxPayload schemas
# ==========================================
class RxPayloadCreate(BaseModel):
    id: Optional[UUID] = Field(default=None, description="Optional ID for updating existing payload")
    name: str
    sequence: Optional[int] = None
    type: RxPayloadType
    size: Optional[int] = Field(default=None, gt=0, description="Size in bytes (required for INPUT)")
    description: Optional[str] = None
    options: List[RxPayloadOptionCreate] = Field(default=[], description="Options (required for SELECT)")


class RxPayloadRead(BaseModel):
    id: UUID
    name: str
    sequence: int
    type: RxPayloadType
    size: Optional[int] = None
    description: Optional[str] = None
    rx_command_id: UUID
    options: List[RxPayloadOptionRead] = []


# ==========================================
# RxCommand schemas
# ==========================================
class RxCommandCreate(BaseModel):
    opcode: int = Field(..., ge=0, le=255, description="Opcode byte (0-255 / 0x00-0xFF)")
    name: str
    description: Optional[str] = None
    tags: Optional[str] = Field(default=None, description="Comma-separated tags, e.g. 'work,hard'")
    payloads: List[RxPayloadCreate] = []

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, value: Optional[str]) -> Optional[str]:
        return normalize_tags(value)


class RxCommandListItem(BaseModel):
    id: UUID
    opcode: int
    name: str
    description: Optional[str] = None
    tags: Optional[str] = None


class RxCommandRead(BaseModel):
    id: UUID
    opcode: int
    name: str
    description: Optional[str] = None
    tags: Optional[str] = None
    payloads: List[RxPayloadRead] = []
