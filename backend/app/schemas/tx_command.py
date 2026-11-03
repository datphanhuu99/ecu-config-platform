from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from uuid import UUID
from app.models.tx_command import TxPayloadType
from app.utils.tags import normalize_tags


# ==========================================
# TxPayloadOption schemas
# ==========================================
class TxPayloadOptionCreate(BaseModel):
    id: Optional[UUID] = Field(default=None, description="Optional ID for updating existing option")
    name: str = Field(..., description="Display name for the UI")
    value: str = Field(..., description="Actual value to be parsed and sent (e.g. '125000' or '1')")


class TxPayloadOptionRead(BaseModel):
    id: UUID
    name: str
    value: str
    payload_id: UUID


# ==========================================
# TxPayload schemas
# ==========================================
class TxPayloadCreate(BaseModel):
    id: Optional[UUID] = Field(default=None, description="Optional ID for updating existing payload")
    name: str
    size: int = Field(..., gt=0, description="Size in bytes")
    description: Optional[str] = None
    type: TxPayloadType
    value: Optional[str] = None
    options: List[TxPayloadOptionCreate] = []


class TxPayloadRead(BaseModel):
    id: UUID
    name: str
    sequence: int
    size: int
    description: Optional[str] = None
    type: TxPayloadType
    value: Optional[str] = None
    tx_command_id: UUID


class TxPayloadReadWithOptions(TxPayloadRead):
    options: List[TxPayloadOptionRead] = []


# ==========================================
# TxCommand schemas
# ==========================================
class TxCommandCreate(BaseModel):
    opcode: int = Field(..., ge=0, le=255, description="Opcode byte (0-255 / 0x00-0xFF)")
    name: str
    description: Optional[str] = None
    tags: Optional[str] = Field(default=None, description="Comma-separated tags, e.g. 'work,hard'")

    @field_validator("tags")
    @classmethod
    def normalize_tags(cls, value: Optional[str]) -> Optional[str]:
        return normalize_tags(value)


class TxCommandCreateWithPayloads(TxCommandCreate):
    payloads: List[TxPayloadCreate] = []


class TxCommandRead(BaseModel):
    id: UUID
    opcode: int
    name: str
    description: Optional[str] = None
    tags: Optional[str] = None


class TxCommandReadWithPayloads(TxCommandRead):
    payloads: List[TxPayloadReadWithOptions] = []
