from enum import Enum
from typing import List, Optional
from sqlmodel import SQLModel, Field, Relationship


class PayloadType(str, Enum):
    SELECT = "SELECT"
    INPUT = "INPUT"


class TxCommand(SQLModel, table=True):
    id: int = Field(
        primary_key=True,
        description="ID of the command set by user (e.g., 0x01, 0x02)"
    )
    name: str
    description: Optional[str] = None
    
    payloads: List["Payload"] = Relationship(
        back_populates="tx_command",
        sa_relationship_kwargs={
            "cascade": "all, delete-orphan",
            "order_by": "Payload.sequence"
        }
    )


class Payload(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    sequence: int = Field(description="Order position in the byte frame (e.g. 1, 2, 3...)")
    size: int = Field(description="Size in bytes")
    description: Optional[str] = None
    type: PayloadType
    value: Optional[str] = Field(default=None, description="Default value if type is INPUT")
    tx_command_id: int = Field(foreign_key="txcommand.id", ondelete="CASCADE")
    
    tx_command: Optional[TxCommand] = Relationship(back_populates="payloads")
    options: List["PayloadOption"] = Relationship(
        back_populates="payload",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class PayloadOption(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(description="Display name for the UI")
    value: str = Field(description="Actual value to be parsed and sent (e.g. '125000' or '1')")
    payload_id: int = Field(foreign_key="payload.id", ondelete="CASCADE")
    
    payload: Optional[Payload] = Relationship(back_populates="options")
