from typing import List, Optional
from sqlmodel import Session, select
from sqlalchemy.orm import selectinload

from app.models.tx_command import TxCommand, Payload, PayloadOption


def get_tx_commands(db: Session, skip: int = 0, limit: int = 100) -> List[TxCommand]:
    """Retrieve a list of commands."""
    statement = select(TxCommand).offset(skip).limit(limit)
    return db.exec(statement).all()


def get_tx_command_by_id(db: Session, command_id: int) -> Optional[TxCommand]:
    """
    Retrieve a specific command by ID with its full nested structure (Payloads and Options) via eager loading.
    Using selectinload prevents Lazy Loading errors after the session is closed.
    """
    statement = (
        select(TxCommand)
        .where(TxCommand.id == command_id)
        .options(
            selectinload(TxCommand.payloads).selectinload(Payload.options)
        )
    )
    return db.exec(statement).first()


def create_tx_command(db: Session, command: TxCommand) -> TxCommand:
    """Basic creation for a single TxCommand."""
    db.add(command)
    db.commit()
    db.refresh(command)
    return command


def create_tx_command_full(db: Session, command_data: dict, payloads_data: List[dict]) -> TxCommand:
    """
    Utility function to create the entire nested structure within a single transaction.
    - command_data: Data for the TxCommand.
    - payloads_data: List of payload data dictionaries (each can contain an 'options' key).
    """
    db_command = TxCommand(**command_data)
    
    for p_data in payloads_data:
        # Extract options from payload data if present
        options_data = p_data.pop("options", [])
        db_payload = Payload(**p_data)
        
        for o_data in options_data:
            db_option = PayloadOption(**o_data)
            db_payload.options.append(db_option)
            
        db_command.payloads.append(db_payload)
        
    db.add(db_command)
    db.commit()
    db.refresh(db_command)
    return db_command


def update_tx_command(db: Session, command_id: int, command_data: dict) -> Optional[TxCommand]:
    """
    Update basic fields (e.g., name, description) of a TxCommand.
    Does NOT update nested payloads or options.
    """
    db_command = db.get(TxCommand, command_id)
    if not db_command:
        return None
        
    for key, value in command_data.items():
        if key not in ["id", "payloads"] and hasattr(db_command, key):
            setattr(db_command, key, value)
            
    db.add(db_command)
    db.commit()
    db.refresh(db_command)
    return db_command


def update_tx_command_full(db: Session, command_id: int, command_data: dict, payloads_data: List[dict]) -> Optional[TxCommand]:
    """
    Sync a TxCommand and its nested Payloads & Options to preserve IDs.
    Strategy: 
    - Update existing items if ID matches.
    - Create new items if no ID is provided.
    - Delete items that are missing from the input data.
    """
    db_command = get_tx_command_by_id(db, command_id)
    if not db_command:
        return None
        
    # 1. Update basic command fields
    for key, value in command_data.items():
        if key not in ["id", "payloads"] and hasattr(db_command, key):
            setattr(db_command, key, value)
            
    incoming_payload_ids = [p.get("id") for p in payloads_data if p.get("id") is not None]
    
    # 2. Delete payloads that are no longer in the incoming data
    for existing_payload in list(db_command.payloads):
        if existing_payload.id not in incoming_payload_ids:
            db_command.payloads.remove(existing_payload)
            db.delete(existing_payload)

    # 3. Upsert Payloads
    for p_data in payloads_data:
        options_data = p_data.pop("options", [])
        p_id = p_data.get("id")
        
        if p_id:
            db_payload = next((p for p in db_command.payloads if p.id == p_id), None)
            if db_payload:
                for k, v in p_data.items():
                    if hasattr(db_payload, k) and k != "id":
                        setattr(db_payload, k, v)
            else:
                p_data["tx_command_id"] = db_command.id
                db_payload = Payload(**p_data)
                db_command.payloads.append(db_payload)
        else:
            p_data["tx_command_id"] = db_command.id
            db_payload = Payload(**p_data)
            db_command.payloads.append(db_payload)
            
        # 4. Upsert Options inside the current Payload
        incoming_option_ids = [o.get("id") for o in options_data if o.get("id") is not None]
        
        for existing_option in list(db_payload.options):
            if existing_option.id not in incoming_option_ids:
                db_payload.options.remove(existing_option)
                db.delete(existing_option)
                
        for o_data in options_data:
            o_id = o_data.get("id")
            if o_id:
                db_option = next((o for o in db_payload.options if o.id == o_id), None)
                if db_option:
                    for k, v in o_data.items():
                        if hasattr(db_option, k) and k != "id":
                            setattr(db_option, k, v)
                else:
                    db_option = PayloadOption(**o_data)
                    db_payload.options.append(db_option)
            else:
                db_option = PayloadOption(**o_data)
                db_payload.options.append(db_option)
                
    db.add(db_command)
    db.commit()
    db.refresh(db_command)
    return get_tx_command_by_id(db, command_id)


def delete_tx_command(db: Session, command_id: int) -> bool:
    """Delete a command."""
    db_command = db.get(TxCommand, command_id)
    if not db_command:
        return False
    db.delete(db_command)
    db.commit()
    return True
