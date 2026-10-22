from datetime import datetime
from typing import List, Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.common import ActionResponse


class ImportEntry(BaseModel):
    """One command the import wrote; the frontend renders this list as a downloadable log file."""
    kind: Literal["TX", "RX"]
    action: Literal["created", "updated"]
    id: UUID
    opcode: int
    name: str


class ImportResponse(ActionResponse):
    imported_at: datetime
    entries: List[ImportEntry]
