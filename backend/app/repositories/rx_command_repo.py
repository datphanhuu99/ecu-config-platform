from typing import List, Optional
from uuid import UUID
from sqlmodel import Session, select
from sqlalchemy.orm import selectinload

from app.models.rx_command import RxCommand, RxPayload, RxPayloadOption, RxPayloadOptionBit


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

    incoming_payload_ids = [p.get("id") for p in payloads_data if p.get("id") is not None]

    # 2. Delete payloads no longer in the incoming data
    for existing_payload in list(db_command.payloads):
        if str(existing_payload.id) not in [str(i) for i in incoming_payload_ids]:
            db_command.payloads.remove(existing_payload)
            db.delete(existing_payload)

    # 3. Upsert Payloads
    for p_data in payloads_data:
        options_data = p_data.pop("options", [])
        p_id = p_data.get("id")

        if p_id:
            db_payload = next((p for p in db_command.payloads if str(p.id) == str(p_id)), None)
            if db_payload:
                for k, v in p_data.items():
                    if hasattr(db_payload, k) and k != "id":
                        setattr(db_payload, k, v)
            else:
                p_data.pop("id", None)
                p_data["rx_command_id"] = db_command.id
                db_payload = RxPayload(**p_data)
                db_command.payloads.append(db_payload)
        else:
            p_data.pop("id", None)
            p_data["rx_command_id"] = db_command.id
            db_payload = RxPayload(**p_data)
            db_command.payloads.append(db_payload)

        # 4. Upsert Options inside the current Payload
        incoming_option_ids = [o.get("id") for o in options_data if o.get("id") is not None]

        for existing_option in list(db_payload.options):
            if str(existing_option.id) not in [str(i) for i in incoming_option_ids]:
                db_payload.options.remove(existing_option)
                db.delete(existing_option)

        for o_data in options_data:
            bits_data = o_data.pop("bits", [])
            o_id = o_data.get("id")

            if o_id:
                db_option = next((opt for opt in db_payload.options if str(opt.id) == str(o_id)), None)
                if db_option:
                    for k, v in o_data.items():
                        if hasattr(db_option, k) and k != "id":
                            setattr(db_option, k, v)
                else:
                    o_data.pop("id", None)
                    db_option = RxPayloadOption(**o_data)
                    db_payload.options.append(db_option)
            else:
                o_data.pop("id", None)
                db_option = RxPayloadOption(**o_data)
                db_payload.options.append(db_option)

            # 5. Upsert Bits inside the current Option
            incoming_bit_ids = [b.get("id") for b in bits_data if b.get("id") is not None]

            for existing_bit in list(db_option.bits):
                if str(existing_bit.id) not in [str(i) for i in incoming_bit_ids]:
                    db_option.bits.remove(existing_bit)
                    db.delete(existing_bit)

            for b_data in bits_data:
                b_id = b_data.get("id")
                if b_id:
                    db_bit = next((bit for bit in db_option.bits if str(bit.id) == str(b_id)), None)
                    if db_bit:
                        for k, v in b_data.items():
                            if hasattr(db_bit, k) and k != "id":
                                setattr(db_bit, k, v)
                    else:
                        b_data.pop("id", None)
                        db_bit = RxPayloadOptionBit(**b_data)
                        db_option.bits.append(db_bit)
                else:
                    b_data.pop("id", None)
                    db_bit = RxPayloadOptionBit(**b_data)
                    db_option.bits.append(db_bit)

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
