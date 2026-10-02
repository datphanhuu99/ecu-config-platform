from typing import List, Optional
from uuid import UUID
from sqlmodel import Session, select
from sqlalchemy.orm import selectinload

from app.models.rx_command import RxCommand, RxPayload, RxPayloadOption, RxPayloadOptionBit
from app.repositories._tree_sync import sync_children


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


def create_rx_commands_bulk(db: Session, commands_data: List[tuple[dict, List[dict]]]) -> List[RxCommand]:
    """Bulk create RX commands and their nested structures without individual commits."""
    db_commands = []

    for command_data, payloads_data in commands_data:
        db_command = RxCommand(**command_data)

        for p_data in payloads_data:
            options_data = p_data.pop("options", [])
            db_payload = RxPayload(**p_data)

            for o_data in options_data:
                bits_data = o_data.pop("bits", [])
                db_option = RxPayloadOption(**o_data)

                for b_data in bits_data:
                    db_bit = RxPayloadOptionBit(**b_data)
                    db_option.bits.append(db_bit)

                db_payload.options.append(db_option)

            db_command.payloads.append(db_payload)

        db_commands.append(db_command)

    db.add_all(db_commands)
    return db_commands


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


def create_rx_command_full(db: Session, command_data: dict, payloads_data: List[dict]) -> RxCommand:
    """Create the full 4-level RX command structure in a single transaction."""
    db_command = RxCommand(**command_data)

    for p_data in payloads_data:
        options_data = p_data.pop("options", [])
        db_payload = RxPayload(**p_data)

        for o_data in options_data:
            bits_data = o_data.pop("bits", [])
            db_option = RxPayloadOption(**o_data)

            for b_data in bits_data:
                db_bit = RxPayloadOptionBit(**b_data)
                db_option.bits.append(db_bit)

            db_payload.options.append(db_option)

        db_command.payloads.append(db_payload)

    db.add(db_command)
    db.commit()
    db.refresh(db_command)
    return get_rx_command_by_id(db, db_command.id)


def update_rx_command_full(
    db: Session, id: UUID, command_data: dict, payloads_data: List[dict]
) -> Optional[RxCommand]:
    """
    Sync an RxCommand and its nested Payloads, Options, and Bits.
    Strategy:
    - Update existing items if ID matches.
    - Create new items if no ID is provided or not found.
    - Delete items that are missing from the incoming request.
    """
    db_command = get_rx_command_by_id(db, id)
    if not db_command:
        return None

    # 1. Update basic command fields
    for key, value in command_data.items():
        if key not in ["id", "payloads"] and hasattr(db_command, key):
            setattr(db_command, key, value)

    def sync_bits(session: Session, option: RxPayloadOption, bits: List[dict]) -> None:
        sync_children(session, option.bits, bits, RxPayloadOptionBit)

    def sync_options(session: Session, payload: RxPayload, options: List[dict]) -> None:
        sync_children(
            session, payload.options, options, RxPayloadOption,
            nested_key="bits", nested_sync=sync_bits,
        )

    sync_children(
        db, db_command.payloads, payloads_data, RxPayload,
        nested_key="options", nested_sync=sync_options,
    )

    db.add(db_command)
    db.commit()
    db.refresh(db_command)
    return get_rx_command_by_id(db, id)


def delete_rx_command(db: Session, id: UUID) -> bool:
    """Delete an RX command by ID; cascades to all child payloads, options, and bits."""
    db_command = db.get(RxCommand, id)
    if not db_command:
        return False
    db.delete(db_command)
    db.commit()
    return True
