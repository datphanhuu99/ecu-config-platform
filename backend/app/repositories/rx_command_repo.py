from typing import List, Optional
from uuid import UUID
from sqlmodel import Session, select
from sqlalchemy.orm import selectinload

from app.models.rx_command import RxCommand, RxPayload, RxPayloadOption


def get_rx_commands(db: Session, offset: int = 0, limit: int = 100) -> List[RxCommand]:
    """Retrieve a summary list of RX commands."""
    statement = select(RxCommand).offset(offset).limit(limit)
    return db.exec(statement).all()


def get_existing_rx_ids(db: Session, ids: List[UUID]) -> List[UUID]:
    """Check which of the given IDs already exist in the database."""
    if not ids:
        return []
    statement = select(RxCommand.id).where(RxCommand.id.in_(ids))
    return db.exec(statement).all()


def add_rx_commands(db: Session, commands: List[RxCommand]) -> None:
    """Stage commands (with their nested tree) without committing."""
    db.add_all(commands)


def get_all_rx_commands_full(db: Session) -> List[RxCommand]:
    """Retrieve all commands with their full 4-level nested relations for caching."""
    statement = (
        select(RxCommand)
        .options(
            selectinload(RxCommand.payloads)
            .selectinload(RxPayload.options)
            .selectinload(RxPayloadOption.bits)
        )
    )
    return db.exec(statement).all()


def get_rx_command_by_id(db: Session, id: UUID) -> Optional[RxCommand]:
    """Retrieve a specific RX command by ID with its full 4-level nested structure."""
    statement = (
        select(RxCommand)
        .where(RxCommand.id == id)
        .options(
            selectinload(RxCommand.payloads)
            .selectinload(RxPayload.options)
            .selectinload(RxPayloadOption.bits)
        )
    )
    return db.exec(statement).first()


def get_rx_commands_by_ids_full(db: Session, ids: List[UUID]) -> List[RxCommand]:
    """Retrieve multiple RX commands by ID with full 4-level nested structure."""
    if not ids:
        return []
    statement = (
        select(RxCommand)
        .where(RxCommand.id.in_(ids))
        .options(
            selectinload(RxCommand.payloads)
            .selectinload(RxPayload.options)
            .selectinload(RxPayloadOption.bits)
        )
    )
    return db.exec(statement).all()


def save_rx_command(db: Session, command: RxCommand) -> None:
    """Persist a new or modified command tree in one commit."""
    db.add(command)
    db.commit()


def delete_rx_commands(db: Session, ids: List[UUID]) -> List[UUID]:
    """
    Delete every command in `ids` in one commit, or none of them.
    Returns the ids that were not found; when that list is not empty nothing is deleted.
    ORM deletes (not a bulk DELETE) so the child cascade still runs.
    """
    commands = db.exec(select(RxCommand).where(RxCommand.id.in_(ids))).all()
    missing = sorted(set(ids) - {c.id for c in commands}, key=str)
    if missing:
        return missing
    for command in commands:
        db.delete(command)
    db.commit()
    return []


def delete_rx_command(db: Session, id: UUID) -> bool:
    """Delete an RX command by ID; cascades to all child payloads, options, and bits."""
    db_command = db.get(RxCommand, id)
    if not db_command:
        return False
    db.delete(db_command)
    db.commit()
    return True
