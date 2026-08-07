from fastapi import APIRouter, Depends, status
from sqlmodel import Session
from typing import List

from app.db.session import get_session
from app.services.tx_command_service import TxCommandService
from app.dtos.tx_command import (
    TxCommandRead, TxCommandReadWithPayloads, TxCommandCreateWithPayloads
)

router = APIRouter()


@router.get("/", response_model=List[TxCommandRead])
def get_commands(offset: int = 0, limit: int = 100, db: Session = Depends(get_session)):
    """Retrieve a list of commands."""
    return TxCommandService.get_all(db, offset=offset, limit=limit)


@router.get("/{command_id}", response_model=TxCommandReadWithPayloads)
def get_command(command_id: int, db: Session = Depends(get_session)):
    """Retrieve a specific command by ID with its full nested structure."""
    return TxCommandService.get_by_id(db, command_id)


@router.post("/", response_model=TxCommandReadWithPayloads, status_code=status.HTTP_201_CREATED)
def create_command(payload: TxCommandCreateWithPayloads, db: Session = Depends(get_session)):
    """Create a new command with nested payloads and options."""
    return TxCommandService.create(db, payload)


@router.put("/{command_id}", response_model=TxCommandReadWithPayloads)
def update_command(command_id: int, payload: TxCommandCreateWithPayloads, db: Session = Depends(get_session)):
    """Update a command and sync its nested payloads and options."""
    return TxCommandService.update(db, command_id, payload)


@router.delete("/{command_id}")
def delete_command(command_id: int, db: Session = Depends(get_session)):
    """Delete a command."""
    TxCommandService.delete(db, command_id)
    return {"success": True, "message": "Command deleted successfully"}

