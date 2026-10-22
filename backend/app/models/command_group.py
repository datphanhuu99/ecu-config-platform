import uuid
from typing import List, Optional
from sqlmodel import SQLModel, Field, Relationship


class CommandGroup(SQLModel, table=True):
    __tablename__ = "command_group"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(unique=True, index=True)
    description: Optional[str] = None

    tx_commands: List["TxCommand"] = Relationship(back_populates="group")
    rx_commands: List["RxCommand"] = Relationship(back_populates="group")
