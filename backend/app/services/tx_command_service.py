from fastapi import HTTPException, status
from sqlmodel import Session
from typing import List

from app.repositories import tx_command_repo
from app.dtos.tx_command import TxCommandCreateWithPayloads
from app.models.tx_command import TxCommand, PayloadType


class TxCommandValidator:
    @staticmethod
    def validate_unique_payload_names(payloads: list):
        """Validate that all payloads within a command have unique names."""
        names = set()
        for p in payloads:
            if p.name in names:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Duplicate payload name found: '{p.name}'. Payload names must be unique within a command."
                )
            names.add(p.name)

    @staticmethod
    def validate_payload_options(payloads: list):
        """Validate that options value does not exceed the allowed payload byte size."""
        for p in payloads:
            max_value = (1 << (p.size * 8)) - 1     # Calculate max unsigned integer for the given byte size
            
            if p.type == PayloadType.SELECT:
                for opt in p.options:
                    try:
                        # Force purely decimal input validation
                        val = int(opt.value)
                        if val < 0 or val > max_value:
                            raise ValueError()
                    except ValueError:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Option '{opt.name}' in payload '{p.name}' has invalid value '{opt.value}'. "
                                   f"Must be an unsigned integer between 0 and {max_value} (size: {p.size} bytes)."
                        )
            elif p.type == PayloadType.INPUT and getattr(p, "value", None) is not None:
                try:
                    # Force purely decimal input validation
                    val = int(p.value)
                    if val < 0 or val > max_value:
                        raise ValueError()
                except ValueError:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Value '{p.value}' in payload '{p.name}' is invalid. "
                               f"Must be an unsigned integer between 0 and {max_value} (size: {p.size} bytes)."
                    )


class TxCommandService:

    @staticmethod
    def get_all(db: Session, offset: int = 0, limit: int = 100) -> List[TxCommand]:
        """Retrieve a list of commands."""
        return tx_command_repo.get_tx_commands(db, offset, limit)

    @staticmethod
    def get_by_id(db: Session, command_id: int) -> TxCommand:
        """Retrieve a specific command with its nested structure."""
        command = tx_command_repo.get_tx_command_by_id(db, command_id)
        if not command:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Command not found")
        return command

    @staticmethod
    def create(db: Session, payload: TxCommandCreateWithPayloads) -> TxCommand:
        """Create a new command with its nested structure."""
        # Check for duplicate ID
        existing = tx_command_repo.get_tx_command_by_id(db, payload.id)
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Command ID already exists")

        TxCommandValidator.validate_unique_payload_names(payload.payloads)
        TxCommandValidator.validate_payload_options(payload.payloads)
            
        # Prepare data for the Repository layer
        command_data = payload.model_dump(exclude={"payloads"})
        payloads_data = payload.model_dump().get("payloads", [])
        
        for idx, p_data in enumerate(payloads_data):
            p_data["sequence"] = idx + 1

        return tx_command_repo.create_tx_command_full(db, command_data, payloads_data)

    @staticmethod
    def update(db: Session, command_id: int, payload: TxCommandCreateWithPayloads) -> TxCommand:
        """Update a command and sync its nested data."""
        # Validate ID match
        if payload.id != command_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot change command ID via update")
            
        TxCommandValidator.validate_unique_payload_names(payload.payloads)
        TxCommandValidator.validate_payload_options(payload.payloads)
            
        command_data = payload.model_dump(exclude={"payloads"})
        payloads_data = payload.model_dump().get("payloads", [])
        
        for idx, p_data in enumerate(payloads_data):
            p_data["sequence"] = idx + 1

        updated = tx_command_repo.update_tx_command_full(db, command_id, command_data, payloads_data)
        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Command not found")
        return updated

    @staticmethod
    def delete(db: Session, command_id: int):
        """Delete a command from the system."""
        success = tx_command_repo.delete_tx_command(db, command_id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Command not found")
