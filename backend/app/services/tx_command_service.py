from fastapi import HTTPException, status
from sqlmodel import Session
from typing import List
from uuid import UUID

from app.repositories import tx_command_repo
from app.schemas.tx_command import TxCommandCreateWithPayloads
from app.models.tx_command import TxCommand
from app.validators.tx_command_validator import TxCommandValidator

class TxCommandService:

    @staticmethod
    def get_all(db: Session, offset: int = 0, limit: int = 100) -> List[TxCommand]:
        """Retrieve a list of commands."""
        return tx_command_repo.get_tx_commands(db, offset, limit)

    @staticmethod
    def get_all_full(db: Session) -> List[TxCommand]:
        """Retrieve all commands with their full nested structure."""
        return tx_command_repo.get_tx_commands_full(db)

    @staticmethod
    def get_by_id(db: Session, id: UUID) -> TxCommand:
        """Retrieve a specific command with its nested structure."""
        command = tx_command_repo.get_tx_command_by_id(db, id)
        if not command:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Command not found")
        return command

    @staticmethod
    def create(db: Session, payload: TxCommandCreateWithPayloads) -> TxCommand:
        """Create a new command with its nested structure."""
        TxCommandValidator.validate_unique_payload_names(payload.payloads)
        TxCommandValidator.validate_payload_options(payload.payloads)
            
        # Prepare data for the Repository layer
        command_data = payload.model_dump(exclude={"payloads"})
        payloads_data = payload.model_dump().get("payloads", [])
        
        for idx, p_data in enumerate(payloads_data):
            p_data["sequence"] = idx + 1

        return tx_command_repo.create_tx_command_full(db, command_data, payloads_data)

    @staticmethod
    def update(db: Session, id: UUID, payload: TxCommandCreateWithPayloads) -> TxCommand:
        """Update a command and sync its nested data."""
        existing = tx_command_repo.get_tx_command_by_id(db, id)
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Command not found")
            
        TxCommandValidator.validate_unique_payload_names(payload.payloads)
        TxCommandValidator.validate_payload_options(payload.payloads)
            
        command_data = payload.model_dump(exclude={"payloads"})
        payloads_data = payload.model_dump().get("payloads", [])

        for idx, p_data in enumerate(payloads_data):
            p_data["sequence"] = idx + 1

        updated = tx_command_repo.update_tx_command_full(db, id, command_data, payloads_data)
        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Command not found")
        return updated

    @staticmethod
    def delete(db: Session, id: UUID):
        """Delete a command from the system."""
        success = tx_command_repo.delete_tx_command(db, id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Command not found")
