from app.core.exceptions import NotFoundError
from sqlmodel import Session
from typing import List
from uuid import UUID

from app.repositories import tx_command_repo
from app.services.commands.command_tree_builder import apply_tx_update, build_tx_command
from app.utils.nested_sync import split_command_payload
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
            raise NotFoundError("Command not found")
        return command

    @staticmethod
    def create(db: Session, payload: TxCommandCreateWithPayloads) -> TxCommand:
        """Create a new command with its nested structure."""
        TxCommandValidator.validate_unique_payload_names(payload.payloads)
        TxCommandValidator.validate_payload_options(payload.payloads)

        command = build_tx_command(*split_command_payload(payload))
        tx_command_repo.save_tx_command(db, command)
        return tx_command_repo.get_tx_command_by_id(db, command.id)

    @staticmethod
    def update(db: Session, id: UUID, payload: TxCommandCreateWithPayloads) -> TxCommand:
        """Update a command and sync its nested data."""
        command = tx_command_repo.get_tx_command_by_id(db, id)
        if not command:
            raise NotFoundError("Command not found")

        TxCommandValidator.validate_unique_payload_names(payload.payloads)
        TxCommandValidator.validate_payload_options(payload.payloads)

        apply_tx_update(command, *split_command_payload(payload))
        tx_command_repo.save_tx_command(db, command)
        return tx_command_repo.get_tx_command_by_id(db, id)

    @staticmethod
    def delete(db: Session, id: UUID):
        """Delete a command from the system."""
        success = tx_command_repo.delete_tx_command(db, id)
        if not success:
            raise NotFoundError("Command not found")

    @staticmethod
    def delete_many(db: Session, ids: List[UUID]) -> None:
        """Delete several commands atomically; any unknown id aborts the whole request."""
        missing = tx_command_repo.delete_tx_commands(db, ids)
        if missing:
            raise NotFoundError(f"Commands not found: {', '.join(str(i) for i in missing)}")
