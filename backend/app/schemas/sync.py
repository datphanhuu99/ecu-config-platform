from datetime import datetime
from typing import Any, List, Literal, Optional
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


class ImportFieldChange(BaseModel):
    """One scalar field that differs between the incoming command/payload and what's in the DB."""
    field: str
    old: Any = None
    new: Any = None


class ImportPayloadChange(BaseModel):
    """One payload's status when diffing a conflicting command's payload list."""
    status: Literal["added", "removed", "modified"]
    name: str
    existing_name: Optional[str] = None
    fields: List[ImportFieldChange] = []


class ImportPreviewEntry(BaseModel):
    """
    One command found in an uploaded package, before anything is written.
    `action = "conflict"` means `id` already exists in the DB; `existing_name`/
    `existing_opcode` are its current values so the frontend can show incoming
    vs. current side by side. `field_changes`/`payload_changes` detail exactly
    what differs so the frontend can show it before the user accepts or skips
    the overwrite.
    """
    kind: Literal["TX", "RX"]
    action: Literal["create", "conflict"]
    id: UUID
    opcode: int
    name: str
    existing_name: Optional[str] = None
    existing_opcode: Optional[int] = None
    field_changes: List[ImportFieldChange] = []
    payload_changes: List[ImportPayloadChange] = []


class ImportPreviewResponse(BaseModel):
    entries: List[ImportPreviewEntry]
