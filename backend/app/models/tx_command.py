import uuid
from enum import Enum
from typing import List, Optional
from sqlmodel import SQLModel, Field, Relationship


class TxPayloadType(str, Enum):
    SELECT = "SELECT"
    INPUT = "INPUT"


class TxCommand(SQLModel, table=True):
    __tablename__ = "tx_command"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    opcode: int = Field(
        index=True,
        description="Command opcode byte (e.g., 0x01, 0x02, range 0-255)."
    )
    name: str
    description: Optional[str] = None
    group_id: Optional[uuid.UUID] = Field(default=None, foreign_key="command_group.id")

    payloads: List["TxPayload"] = Relationship(
        back_populates="tx_command",
        sa_relationship_kwargs={
            "cascade": "all, delete-orphan",
            "order_by": "TxPayload.sequence"
        }
    )
    group: Optional["CommandGroup"] = Relationship(back_populates="tx_commands")


class TxPayload(SQLModel, table=True):
    __tablename__ = "tx_payload"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str
    type: TxPayloadType
    description: Optional[str] = None
    size: int = Field(description="Size in bytes")
    sequence: int = Field(description="Order position in the byte frame (e.g. 1, 2, 3...)")
    value: Optional[str] = Field(default=None, description="Default value if type is INPUT")
    tx_command_id: Optional[uuid.UUID] = Field(default=None, foreign_key="tx_command.id", ondelete="CASCADE")

    tx_command: Optional[TxCommand] = Relationship(back_populates="payloads")
    options: List["TxPayloadOption"] = Relationship(
        back_populates="payload",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class TxPayloadOption(SQLModel, table=True):
    __tablename__ = "tx_payload_option"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(description="Display name for the UI")
    value: str = Field(description="Actual value to be parsed and sent (e.g. '125000' or '1')")
    payload_id: Optional[uuid.UUID] = Field(default=None, foreign_key="tx_payload.id", ondelete="CASCADE")

    payload: Optional[TxPayload] = Relationship(back_populates="options")
