from typing import List
from uuid import UUID
from app.core.exceptions import NotFoundError
from sqlmodel import Session

from app.models.rx_command import RxCommand
from app.repositories import rx_command_repo
from app.services.commands.command_tree_builder import apply_rx_update, build_rx_command
from app.utils.nested_sync import split_command_payload
from app.schemas.rx_command import RxCommandCreate
from app.validators.rx_command_validator import RxCommandValidator
from app.ecu_communication.dispatcher.rx_registry import rx_registry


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
            raise NotFoundError("RX Command not found")
        return command

    @staticmethod
    def create(db: Session, payload: RxCommandCreate) -> RxCommand:
        """Create a new RX command with its nested payloads, options, and bits."""
        RxCommandValidator.validate_command(payload)

        command = build_rx_command(*split_command_payload(payload))
        rx_command_repo.save_rx_command(db, command)
        created = rx_command_repo.get_rx_command_by_id(db, command.id)
        rx_registry.sync_command(created)
        return created

    @staticmethod
    def update(db: Session, id: UUID, payload: RxCommandCreate) -> RxCommand:
        """Update an RX command and sync its 4-level nested data."""
        command = rx_command_repo.get_rx_command_by_id(db, id)
        if not command:
            raise NotFoundError("RX Command not found")

        RxCommandValidator.validate_command(payload)

        apply_rx_update(command, *split_command_payload(payload))
        rx_command_repo.save_rx_command(db, command)
        updated = rx_command_repo.get_rx_command_by_id(db, id)

        rx_registry.sync_command(updated)
        return updated

    @staticmethod
    def delete(db: Session, id: UUID) -> None:
        """Delete an RX command and remove it from in-memory cache."""
        success = rx_command_repo.delete_rx_command(db, id)
        if not success:
            raise NotFoundError("RX Command not found")
        rx_registry.remove_command(id)

    @staticmethod
    def delete_many(db: Session, ids: List[UUID]) -> None:
        """Delete several RX commands atomically and drop them from the in-memory cache."""
        missing = rx_command_repo.delete_rx_commands(db, ids)
        if missing:
            raise NotFoundError(f"RX Commands not found: {', '.join(str(i) for i in missing)}")
        for id in ids:
            rx_registry.remove_command(id)
