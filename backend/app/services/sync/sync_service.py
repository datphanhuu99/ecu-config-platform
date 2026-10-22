import zipfile
import io
import json
from datetime import datetime, timezone
from typing import List
from uuid import UUID
from pydantic import ValidationError
from sqlmodel import Session
from app.core.exceptions import DomainValidationError

from app.core.config import get_settings
from app.utils.nested_sync import split_command_payload
from app.services.commands.tx_command_service import TxCommandService
from app.services.commands.rx_command_service import RxCommandService
from app.services.commands.command_tree_builder import (
    apply_rx_update,
    apply_tx_update,
    build_rx_command,
    build_tx_command,
)
from app.repositories import tx_command_repo, rx_command_repo
from app.schemas.sync import ImportEntry
from app.schemas.tx_command import TxCommandCreateWithPayloads, TxCommandReadWithPayloads
from app.schemas.rx_command import RxCommandCreate, RxCommandRead
from app.validators.tx_command_validator import TxCommandValidator
from app.validators.rx_command_validator import RxCommandValidator
from app.ecu_communication.dispatcher.rx_registry import rx_registry

# Module-level so tests can monkey-patch without clearing the Settings cache.
MAX_UNCOMPRESSED_BYTES = get_settings().max_uncompressed_bytes


class SyncService:
    @staticmethod
    def create_export_zip(db: Session, tx_ids: list[UUID], rx_ids: list[UUID]) -> io.BytesIO:
        tx_commands = TxCommandService.get_all_full(db)
        if tx_ids:
            tx_commands = [c for c in tx_commands if c.id in set(tx_ids)]

        rx_commands = RxCommandService.get_all_full(db)
        if rx_ids:
            rx_commands = [c for c in rx_commands if c.id in set(rx_ids)]

        metadata = {
            "version": "1.0",
            "export_date": datetime.now(timezone.utc).isoformat(),
            "package_type": "ecu_commands_sync",
            "manifest": {
                "tx_commands": [],
                "rx_commands": []
            }
        }

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
            for tx in tx_commands:
                filepath = f"tx-command-data/{tx.id}.json"
                # Use schema to include nested relationships
                validated_tx = TxCommandReadWithPayloads.model_validate(tx, from_attributes=True)
                zip_file.writestr(filepath, validated_tx.model_dump_json(indent=2))
                metadata["manifest"]["tx_commands"].append(filepath)

            for rx in rx_commands:
                filepath = f"rx-command-data/{rx.id}.json"
                # Use schema to include nested relationships
                validated_rx = RxCommandRead.model_validate(rx, from_attributes=True)
                zip_file.writestr(filepath, validated_rx.model_dump_json(indent=2))
                metadata["manifest"]["rx_commands"].append(filepath)

            # Write metadata.json at root
            zip_file.writestr("metadata.json", json.dumps(metadata, indent=2))

        zip_buffer.seek(0)
        return zip_buffer

    @staticmethod
    def _extract_required_id(data: dict, path: str, kind: str) -> UUID:
        raw_id = data.get("id")
        if raw_id is None:
            raise DomainValidationError(f"Missing required field 'id' in {kind} entry: {path}")
        try:
            return UUID(str(raw_id))
        except (ValueError, TypeError):
            raise DomainValidationError(f"Invalid UUID in {kind} entry {path}: {raw_id}")

    @staticmethod
    def _ensure_unique_ids(ids: list[UUID], kind: str) -> None:
        """Reject a package that declares the same command id twice; the DB check cannot see these."""
        seen: set[UUID] = set()
        for command_id in ids:
            if command_id in seen:
                raise DomainValidationError(f"Duplicate {kind} Command id in package: {command_id}")
            seen.add(command_id)

    @staticmethod
    def process_import_zip(db: Session, zip_file_obj) -> List[ImportEntry]:
        """
        Import a package. A command id already in the DB has its fields and
        payload tree replaced in place — the old command's data is gone, the
        incoming one takes its id. Ids not yet in the DB are created. Still
        all-or-nothing: nothing is written until every entry validates.

        Returns one ImportEntry per command written (TX then RX, package order),
        so the route can hand the caller a log of exactly what the import did.
        """
        try:
            with zipfile.ZipFile(zip_file_obj, "r") as zip_file:
                # Zip-bomb guard: cap total uncompressed size before any read()
                # fully decompresses an entry into RAM.
                total_uncompressed = sum(info.file_size for info in zip_file.infolist())
                if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                    raise DomainValidationError(
                        f"Uncompressed size {total_uncompressed} bytes exceeds "
                        f"limit of {MAX_UNCOMPRESSED_BYTES} bytes."
                    )

                if "metadata.json" not in zip_file.namelist():
                    raise DomainValidationError("Invalid package: metadata.json missing.")

                metadata_bytes = zip_file.read("metadata.json")
                metadata = json.loads(metadata_bytes.decode("utf-8"))

                if metadata.get("package_type") != "ecu_commands_sync":
                    raise DomainValidationError("Invalid package type.")

                manifest = metadata.get("manifest", {})
                tx_paths = manifest.get("tx_commands", [])
                rx_paths = manifest.get("rx_commands", [])

                # Bulk extract and parse IDs to fail fast
                parsed_tx_commands = []
                incoming_tx_ids = []
                for path in tx_paths:
                    if path not in zip_file.namelist():
                        raise DomainValidationError(f"Missing file declared in manifest: {path}")
                    file_bytes = zip_file.read(path)
                    data = json.loads(file_bytes.decode("utf-8"))
                    command_id = SyncService._extract_required_id(data, path, "TX")
                    parsed_tx = TxCommandCreateWithPayloads.model_validate(data)
                    incoming_tx_ids.append(command_id)
                    parsed_tx_commands.append((command_id, parsed_tx))

                SyncService._ensure_unique_ids(incoming_tx_ids, "TX")

                existing_tx_ids: set[UUID] = set()
                if incoming_tx_ids:
                    existing_tx_ids = set(tx_command_repo.get_existing_tx_ids(db, incoming_tx_ids))

                parsed_rx_commands = []
                incoming_rx_ids = []
                for path in rx_paths:
                    if path not in zip_file.namelist():
                        raise DomainValidationError(f"Missing file declared in manifest: {path}")
                    file_bytes = zip_file.read(path)
                    data = json.loads(file_bytes.decode("utf-8"))
                    command_id = SyncService._extract_required_id(data, path, "RX")
                    parsed_rx = RxCommandCreate.model_validate(data)
                    incoming_rx_ids.append(command_id)
                    parsed_rx_commands.append((command_id, parsed_rx))

                SyncService._ensure_unique_ids(incoming_rx_ids, "RX")

                existing_rx_ids: set[UUID] = set()
                if incoming_rx_ids:
                    existing_rx_ids = set(rx_command_repo.get_existing_rx_ids(db, incoming_rx_ids))

                tx_bulk_data = []
                for command_id, parsed_tx in parsed_tx_commands:
                    TxCommandValidator.validate_unique_payload_names(parsed_tx.payloads)
                    TxCommandValidator.validate_payload_options(parsed_tx.payloads)
                    # Same split as the create endpoint: assigns payload `sequence` from list order.
                    command_data, payloads_data = split_command_payload(parsed_tx)
                    command_data["id"] = command_id
                    tx_bulk_data.append((command_data, payloads_data))

                rx_bulk_data = []
                for command_id, parsed_rx in parsed_rx_commands:
                    RxCommandValidator.validate_command(parsed_rx)
                    # Same split as the create endpoint: assigns payload `sequence` from list order.
                    command_data, payloads_data = split_command_payload(parsed_rx)
                    command_data["id"] = command_id
                    rx_bulk_data.append((command_data, payloads_data))

                # Split into "update in place" (id already in DB) and "create new".
                # Fetched with their full tree so apply_tx_update's sync_children can
                # diff and cascade-delete payloads/options that the incoming data dropped.
                existing_tx_by_id = {
                    cmd.id: cmd
                    for cmd in tx_command_repo.get_tx_commands_by_ids_full(db, list(existing_tx_ids))
                } if existing_tx_ids else {}

                new_tx_commands = []
                tx_entries = []
                for command_data, payloads_data in tx_bulk_data:
                    existing = existing_tx_by_id.get(command_data["id"])
                    if existing is not None:
                        apply_tx_update(existing, command_data, payloads_data)
                        action = "updated"
                    else:
                        new_tx_commands.append(build_tx_command(command_data, payloads_data))
                        action = "created"
                    tx_entries.append(ImportEntry(
                        kind="TX", action=action,
                        id=command_data["id"], opcode=command_data["opcode"], name=command_data["name"],
                    ))
                if new_tx_commands:
                    tx_command_repo.add_tx_commands(db, new_tx_commands)

                existing_rx_by_id = {
                    cmd.id: cmd
                    for cmd in rx_command_repo.get_rx_commands_by_ids_full(db, list(existing_rx_ids))
                } if existing_rx_ids else {}

                created_rx = []
                updated_rx_ids = []
                rx_entries = []
                for command_data, payloads_data in rx_bulk_data:
                    existing = existing_rx_by_id.get(command_data["id"])
                    if existing is not None:
                        apply_rx_update(existing, command_data, payloads_data)
                        updated_rx_ids.append(existing.id)
                        action = "updated"
                    else:
                        created_rx.append(build_rx_command(command_data, payloads_data))
                        action = "created"
                    rx_entries.append(ImportEntry(
                        kind="RX", action=action,
                        id=command_data["id"], opcode=command_data["opcode"], name=command_data["name"],
                    ))
                if created_rx:
                    rx_command_repo.add_rx_commands(db, created_rx)

                # Capture IDs before commit to avoid detaching issues
                rx_sync_ids = [cmd.id for cmd in created_rx] + updated_rx_ids

                # Commit all commands in a single transaction
                db.commit()

                # Sync to in-memory registry only after successful commit
                if rx_sync_ids:
                    rx_eager = rx_command_repo.get_rx_commands_by_ids_full(db, rx_sync_ids)
                    for rx_cmd in rx_eager:
                        rx_registry.sync_command(rx_cmd)

                return tx_entries + rx_entries

        except zipfile.BadZipFile:
            raise DomainValidationError("Invalid zip file.")
        except json.JSONDecodeError:
            raise DomainValidationError("Invalid JSON in zip package.")
        except ValidationError as e:
            raise DomainValidationError(f"Invalid command schema: {e.errors()}")
