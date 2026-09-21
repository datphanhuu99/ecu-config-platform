from typing import List
from uuid import UUID
from fastapi import HTTPException, status
from sqlmodel import Session

from app.models.rx_command import RxCommand
from app.repositories import rx_command_repo
from app.schemas.rx_command import RxCommandCreate
from app.validators.rx_command_validator import RxCommandValidator
from app.ecu.protocol.rx_registry import rx_registry


class RxCommandService:
    @staticmethod
    def get_all(db: Session, offset: int = 0, limit: int = 100) -> List[RxCommand]:
        """Retrieve a list of RX commands."""
        return rx_command_repo.get_rx_commands(db, offset, limit)

    @staticmethod
    def get_all_full(db: Session) -> List[RxCommand]:
        """Retrieve all commands with their full nested structure."""
        return rx_command_repo.get_all_rx_commands_full(db)

    @staticmethod
    def get_by_id(db: Session, id: UUID) -> RxCommand:
        """Retrieve a specific RX command with its full 4-level nested structure."""
        command = rx_command_repo.get_rx_command_by_id(db, id)
        if not command:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="RX Command not found")
        return command

    @staticmethod
    def create(db: Session, payload: RxCommandCreate) -> RxCommand:
        """Create a new RX command with its nested payloads, options, and bits."""
        RxCommandValidator.validate_command(payload)

        command_data = payload.model_dump(exclude={"payloads"})
        payloads_data = payload.model_dump().get("payloads", [])

        for idx, p_data in enumerate(payloads_data):
            p_data["sequence"] = idx + 1

        created = rx_command_repo.create_rx_command_full(db, command_data, payloads_data)
        rx_registry.sync_command(created)
        return created

    @staticmethod
    def update(db: Session, id: UUID, payload: RxCommandCreate) -> RxCommand:
        """Update an RX command and sync its 4-level nested data."""
        existing = rx_command_repo.get_rx_command_by_id(db, id)
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="RX Command not found")

        RxCommandValidator.validate_command(payload)

        command_data = payload.model_dump(exclude={"payloads"})
        payloads_data = payload.model_dump().get("payloads", [])

        for idx, p_data in enumerate(payloads_data):
            p_data["sequence"] = idx + 1

        updated = rx_command_repo.update_rx_command_full(db, id, command_data, payloads_data)
        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="RX Command not found")

        rx_registry.sync_command(updated)
        return updated

    @staticmethod
    def delete(db: Session, id: UUID) -> None:
        """Delete an RX command and remove it from in-memory cache."""
        success = rx_command_repo.delete_rx_command(db, id)
        if not success:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="RX Command not found")
        rx_registry.remove_command(id)
