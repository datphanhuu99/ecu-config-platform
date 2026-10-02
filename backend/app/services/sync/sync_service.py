import zipfile
import io
import json
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from pydantic import ValidationError
from sqlmodel import Session
from fastapi import HTTPException

from app.core.config import get_settings
from app.services.commands.tx_command_service import TxCommandService
from app.services.commands.rx_command_service import RxCommandService
from app.services.commands.command_tree_builder import build_rx_command, build_tx_command
from app.repositories import tx_command_repo, rx_command_repo
from app.schemas.tx_command import TxCommandCreateWithPayloads, TxCommandReadWithPayloads
from app.schemas.rx_command import RxCommandCreate, RxCommandRead
from app.validators.tx_command_validator import TxCommandValidator
from app.validators.rx_command_validator import RxCommandValidator
from app.ecu_communication.protocol.rx_registry import rx_registry

# Module-level so tests can monkey-patch without clearing the Settings cache.
MAX_UNCOMPRESSED_BYTES = get_settings().max_uncompressed_bytes


class SyncService:
    @staticmethod
    def _parse_uuid_list(id_string: str) -> set[UUID]:
        """Safely parse a comma-separated string of UUIDs."""
        target_ids = set()
        for i in id_string.split(","):
            i = i.strip()
            if not i:
                continue
            try:
                target_ids.add(UUID(i))
            except ValueError:
                pass
        return target_ids

    @staticmethod
    def create_export_zip(db: Session, tx_ids: Optional[str] = None, rx_ids: Optional[str] = None) -> io.BytesIO:
        tx_commands = TxCommandService.get_all_full(db)
        if tx_ids:
            target_tx = SyncService._parse_uuid_list(tx_ids)
            tx_commands = [c for c in tx_commands if c.id in target_tx]

        rx_commands = RxCommandService.get_all_full(db)
        if rx_ids:
            target_rx = SyncService._parse_uuid_list(rx_ids)
            rx_commands = [c for c in rx_commands if c.id in target_rx]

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
            raise HTTPException(
                status_code=400,
                detail=f"Missing required field 'id' in {kind} entry: {path}",
            )
        try:
            return UUID(str(raw_id))
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid UUID in {kind} entry {path}: {raw_id}",
            )

    @staticmethod
    def process_import_zip(db: Session, zip_file_obj):
        try:
            with zipfile.ZipFile(zip_file_obj, "r") as zip_file:
                # Zip-bomb guard: cap total uncompressed size before any read()
                # fully decompresses an entry into RAM.
                total_uncompressed = sum(info.file_size for info in zip_file.infolist())
                if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"Uncompressed size {total_uncompressed} bytes exceeds "
                            f"limit of {MAX_UNCOMPRESSED_BYTES} bytes."
                        ),
                    )

                if "metadata.json" not in zip_file.namelist():
                    raise HTTPException(status_code=400, detail="Invalid package: metadata.json missing.")

                metadata_bytes = zip_file.read("metadata.json")
                metadata = json.loads(metadata_bytes.decode("utf-8"))

                if metadata.get("package_type") != "ecu_commands_sync":
                    raise HTTPException(status_code=400, detail="Invalid package type.")

                manifest = metadata.get("manifest", {})
                tx_paths = manifest.get("tx_commands", [])
                rx_paths = manifest.get("rx_commands", [])

                # Bulk extract and parse IDs to fail fast
                parsed_tx_commands = []
                incoming_tx_ids = []
                for path in tx_paths:
                    if path not in zip_file.namelist():
                        raise HTTPException(status_code=400, detail=f"Missing file declared in manifest: {path}")
                    file_bytes = zip_file.read(path)
                    data = json.loads(file_bytes.decode("utf-8"))
                    command_id = SyncService._extract_required_id(data, path, "TX")
                    parsed_tx = TxCommandCreateWithPayloads.model_validate(data)
                    incoming_tx_ids.append(command_id)
                    parsed_tx_commands.append((command_id, parsed_tx))

                if incoming_tx_ids:
                    existing_tx = tx_command_repo.get_existing_tx_ids(db, incoming_tx_ids)
                    if existing_tx:
                        raise HTTPException(status_code=409, detail=f"TX Command conflict: {existing_tx[0]} already exists.")

                parsed_rx_commands = []
                incoming_rx_ids = []
                for path in rx_paths:
                    if path not in zip_file.namelist():
                        raise HTTPException(status_code=400, detail=f"Missing file declared in manifest: {path}")
                    file_bytes = zip_file.read(path)
                    data = json.loads(file_bytes.decode("utf-8"))
                    command_id = SyncService._extract_required_id(data, path, "RX")
                    parsed_rx = RxCommandCreate.model_validate(data)
                    incoming_rx_ids.append(command_id)
                    parsed_rx_commands.append((command_id, parsed_rx))

                if incoming_rx_ids:
                    existing_rx = rx_command_repo.get_existing_rx_ids(db, incoming_rx_ids)
                    if existing_rx:
                        raise HTTPException(status_code=409, detail=f"RX Command conflict: {existing_rx[0]} already exists.")

                tx_bulk_data = []
                for command_id, parsed_tx in parsed_tx_commands:
                    TxCommandValidator.validate_unique_payload_names(parsed_tx.payloads)
                    TxCommandValidator.validate_payload_options(parsed_tx.payloads)
                    command_data = parsed_tx.model_dump(exclude={"payloads"}, mode="python")
                    command_data["id"] = command_id
                    payloads_data = parsed_tx.model_dump(mode="python").get("payloads", [])
                    tx_bulk_data.append((command_data, payloads_data))

                rx_bulk_data = []
                for command_id, parsed_rx in parsed_rx_commands:
                    RxCommandValidator.validate_command(parsed_rx)
                    command_data = parsed_rx.model_dump(exclude={"payloads"}, mode="python")
                    command_data["id"] = command_id
                    payloads_data = parsed_rx.model_dump(mode="python").get("payloads", [])
                    rx_bulk_data.append((command_data, payloads_data))

                # If no conflicts, proceed to bulk insert
                if tx_bulk_data:
                    tx_command_repo.add_tx_commands(
                        db, [build_tx_command(cmd, payloads) for cmd, payloads in tx_bulk_data]
                    )

                created_rx = []
                if rx_bulk_data:
                    created_rx = [build_rx_command(cmd, payloads) for cmd, payloads in rx_bulk_data]
                    rx_command_repo.add_rx_commands(db, created_rx)

                # Capture IDs before commit to avoid detaching issues
                created_rx_ids = [cmd.id for cmd in created_rx]

                # Commit all commands in a single transaction
                db.commit()

                # Sync to in-memory registry only after successful commit
                if created_rx_ids:
                    created_rx_eager = rx_command_repo.get_rx_commands_by_ids_full(db, created_rx_ids)
                    for rx_cmd in created_rx_eager:
                        rx_registry.sync_command(rx_cmd)

        except zipfile.BadZipFile:
            raise HTTPException(status_code=400, detail="Invalid zip file.")
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON in zip package.")
        except ValidationError as e:
            raise HTTPException(status_code=400, detail=f"Invalid command schema: {e.errors()}")
