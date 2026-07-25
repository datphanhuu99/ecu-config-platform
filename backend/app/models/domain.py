from datetime import datetime, timezone
from sqlmodel import JSON, Column, Field, SQLModel


def get_utc_now():
    return datetime.now(timezone.utc)

class ConsoleLog(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    direction: str # 'TX' or 'RX'
    command_id: int
    raw_bytes: str
    parsed_data: str | None = None
    timestamp: datetime = Field(default_factory=get_utc_now)

class EcuStatus(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    connected: bool = Field(default=False)
    port: str | None = None
    baudrate: int | None = None
    error_count: int = Field(default=0)
    last_updated: datetime = Field(default_factory=get_utc_now)

class CustomCommandBase(SQLModel):
    name: str = Field(index=True)
    cmd: int = Field(ge=0, le=255)
    data_hex: str
    payload: dict = Field(default_factory=dict, sa_column=Column(JSON))
    length: int
    crc: int
    description: str | None = None

class CustomCommand(CustomCommandBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=get_utc_now)

class CustomCommandCreate(CustomCommandBase):
    pass
