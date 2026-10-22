from typing import List
from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session
from uuid import UUID

from app.db.session import get_session
from app.schemas.common import BulkDeleteRequest
from app.services.commands.rx_command_service import RxCommandService
from app.schemas.rx_command import (
    RxCommandListItem,
    RxCommandRead,
    RxCommandCreate
)

router = APIRouter()


@router.get("/", response_model=List[RxCommandListItem])
def get_commands(
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_session),
):
    """Retrieve a summary list of configured RX commands."""
    return RxCommandService.get_all(db, offset=offset, limit=limit)


@router.get("/{id}", response_model=RxCommandRead)
def get_command(id: UUID, db: Session = Depends(get_session)):
    """Retrieve a specific RX command by ID with its full 4-level nested structure."""
    return RxCommandService.get_by_id(db, id)


@router.post("/", response_model=RxCommandRead, status_code=status.HTTP_201_CREATED)
def create_command(payload: RxCommandCreate, db: Session = Depends(get_session)):
    """Create a new RX command with nested payloads, options, and bits."""
    return RxCommandService.create(db, payload)


@router.put("/{id}", response_model=RxCommandRead)
def update_command(id: UUID, payload: RxCommandCreate, db: Session = Depends(get_session)):
    """Update an RX command and sync its nested payloads, options, and bits."""
    return RxCommandService.update(db, id, payload)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_command(id: UUID, db: Session = Depends(get_session)) -> None:
    """Delete an RX command."""
    RxCommandService.delete(db, id)


@router.post("/bulk-delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_commands(request: BulkDeleteRequest, db: Session = Depends(get_session)) -> None:
    """Delete several RX commands in one transaction; 404 and nothing deleted if any id is unknown."""
    RxCommandService.delete_many(db, request.ids)
