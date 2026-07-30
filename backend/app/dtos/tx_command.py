from pydantic import BaseModel, Field
from typing import List, Optional
from app.models.tx_command import PayloadType

# ==========================================
# PayloadOption DTOs
# ==========================================
class PayloadOptionCreate(BaseModel):
    id: Optional[int] = Field(default=None, description="Optional ID for updating existing option")
    name: str = Field(..., description="Display name for the UI")
    value: str = Field(..., description="Actual value to be parsed and sent (e.g. '125000' or '1')")
    # payload_id is omitted here because backend will automatically assign it when saving nested data

class PayloadOptionRead(BaseModel):
    id: int
    name: str
    value: str
    payload_id: int

# ==========================================
# Payload DTOs
# ==========================================
class PayloadCreate(BaseModel):
    id: Optional[int] = Field(default=None, description="Optional ID for updating existing payload")
    name: str
    sequence: int = Field(..., description="Order position in the byte frame")
    size: int = Field(..., description="Size in bytes")
    description: Optional[str] = None
    type: PayloadType
    value: Optional[str] = None
    options: List[PayloadOptionCreate] = []
    # tx_command_id is omitted here because backend will automatically assign it

class PayloadRead(BaseModel):
    id: int
    name: str
    sequence: int
    size: int
    description: Optional[str] = None
    type: PayloadType
    value: Optional[str] = None
    tx_command_id: int

class PayloadReadWithOptions(PayloadRead):
    options: List[PayloadOptionRead] = []

# ==========================================
# TxCommand DTOs
# ==========================================
class TxCommandCreate(BaseModel):
    id: int = Field(..., description="ID of the command set by user (e.g., 0x01)")
    name: str
    description: Optional[str] = None

class TxCommandCreateWithPayloads(TxCommandCreate):
    payloads: List[PayloadCreate] = []

class TxCommandRead(BaseModel):
    id: int
    name: str
    description: Optional[str] = None

class TxCommandReadWithPayloads(TxCommandRead):
    payloads: List[PayloadReadWithOptions] = []
