from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session
from typing import List
from uuid import UUID

from app.db.session import get_session
from app.schemas.common import BulkDeleteRequest
from app.services.commands.tx_command_service import TxCommandService
from app.schemas.tx_command import (
    TxCommandRead, TxCommandReadWithPayloads, TxCommandCreateWithPayloads
)

router = APIRouter()


@router.get("/", response_model=List[TxCommandRead])
def get_commands(
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_session),
):
    """Retrieve a list of commands."""
    return TxCommandService.get_all(db, offset=offset, limit=limit)


@router.get("/{id}", response_model=TxCommandReadWithPayloads)
def get_command(id: UUID, db: Session = Depends(get_session)):
    """Retrieve a specific command by ID with its full nested structure."""
    return TxCommandService.get_by_id(db, id)


@router.post("/", response_model=TxCommandReadWithPayloads, status_code=status.HTTP_201_CREATED)
def create_command(payload: TxCommandCreateWithPayloads, db: Session = Depends(get_session)):
    """Create a new command with nested payloads and options."""
    return TxCommandService.create(db, payload)


@router.put("/{id}", response_model=TxCommandReadWithPayloads)
def update_command(id: UUID, payload: TxCommandCreateWithPayloads, db: Session = Depends(get_session)):
    """Update a command and sync its nested payloads and options."""
    return TxCommandService.update(db, id, payload)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_command(id: UUID, db: Session = Depends(get_session)) -> None:
    """Delete a command."""
    TxCommandService.delete(db, id)


@router.post("/bulk-delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_commands(request: BulkDeleteRequest, db: Session = Depends(get_session)) -> None:
    """Delete several commands in one transaction; 404 and nothing deleted if any id is unknown."""
    TxCommandService.delete_many(db, request.ids)
