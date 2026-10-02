from typing import List, Optional
from uuid import UUID
from sqlmodel import Session, select
from sqlalchemy.orm import selectinload

from app.models.tx_command import TxCommand, TxPayload


def get_tx_commands(db: Session, offset: int = 0, limit: int = 100) -> List[TxCommand]:
    """Retrieve a list of commands."""
    statement = select(TxCommand).offset(offset).limit(limit)
    return db.exec(statement).all()


def get_existing_tx_ids(db: Session, ids: List[UUID]) -> List[UUID]:
    """Check which of the given IDs already exist in the database."""
    if not ids:
        return []
    statement = select(TxCommand.id).where(TxCommand.id.in_(ids))
    return db.exec(statement).all()


def add_tx_commands(db: Session, commands: List[TxCommand]) -> None:
    """Stage commands (with their nested tree) without committing."""
    db.add_all(commands)


def get_tx_commands_full(db: Session) -> List[TxCommand]:
    """Retrieve all commands with their full nested structure (Payloads and Options)."""
    statement = (
        select(TxCommand)
        .options(
            selectinload(TxCommand.payloads).selectinload(TxPayload.options)
        )
    )
    return db.exec(statement).all()


def get_tx_command_by_id(db: Session, id: UUID) -> Optional[TxCommand]:
    """
    Retrieve a specific command by ID with its full nested structure (Payloads and Options) via eager loading.
    Using selectinload prevents Lazy Loading errors after the session is closed.
    """
    statement = (
        select(TxCommand)
        .where(TxCommand.id == id)
        .options(
            selectinload(TxCommand.payloads).selectinload(TxPayload.options)
        )
    )
    return db.exec(statement).first()


def save_tx_command(db: Session, command: TxCommand) -> None:
    """Persist a new or modified command tree in one commit."""
    db.add(command)
    db.commit()


def delete_tx_command(db: Session, id: UUID) -> bool:
    """Delete a command."""
    db_command = db.get(TxCommand, id)
    if not db_command:
        return False
    db.delete(db_command)
    db.commit()
    return True
