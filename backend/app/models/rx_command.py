import uuid
from enum import Enum
from typing import List, Optional
from sqlmodel import SQLModel, Field, Relationship


class RxPayloadType(str, Enum):
    SELECT = "SELECT"
    INPUT = "INPUT"


class RxCommand(SQLModel, table=True):
    __tablename__ = "rx_command"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    opcode: int = Field(
        index=True,
        description="Command opcode byte (e.g., 0x01, 0x1A, range 0-255)."
    )
    name: str
    description: Optional[str] = None
    group_id: Optional[uuid.UUID] = Field(default=None, foreign_key="command_group.id")

    payloads: List["RxPayload"] = Relationship(
        back_populates="rx_command",
        sa_relationship_kwargs={
            "cascade": "all, delete-orphan",
            "order_by": "RxPayload.sequence"
        }
    )
    group: Optional["CommandGroup"] = Relationship(back_populates="rx_commands")


class RxPayload(SQLModel, table=True):
    __tablename__ = "rx_payload"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str
    sequence: int = Field(description="Order position in the byte frame (1, 2, 3...)")
    type: RxPayloadType = Field(description="Payload field type")
    size: Optional[int] = Field(default=None, description="Size in bytes when type is INPUT")
    description: Optional[str] = None
    rx_command_id: Optional[uuid.UUID] = Field(default=None, foreign_key="rx_command.id", ondelete="CASCADE")

    rx_command: Optional[RxCommand] = Relationship(back_populates="payloads")
    options: List["RxPayloadOption"] = Relationship(
        back_populates="payload",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class RxPayloadOption(SQLModel, table=True):
    __tablename__ = "rx_payload_option"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(description="Display or sub-field group name")
    size: int = Field(description="Size in bytes for this option")
    rx_payload_id: Optional[uuid.UUID] = Field(default=None, foreign_key="rx_payload.id", ondelete="CASCADE")

    payload: Optional[RxPayload] = Relationship(back_populates="options")
    bits: List["RxPayloadOptionBit"] = Relationship(
        back_populates="option",
        sa_relationship_kwargs={
            "cascade": "all, delete-orphan",
            "order_by": "RxPayloadOptionBit.start_bit"
        }
    )


class RxPayloadOptionBit(SQLModel, table=True):
    __tablename__ = "rx_payload_option_bit"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(description="Name of the bit field (e.g., 'ENABLE', 'FAULT')")
    start_bit: int = Field(description="0-based index of the single bit inside option")
    option_id: Optional[uuid.UUID] = Field(default=None, foreign_key="rx_payload_option.id", ondelete="CASCADE")

    option: Optional[RxPayloadOption] = Relationship(back_populates="bits")
