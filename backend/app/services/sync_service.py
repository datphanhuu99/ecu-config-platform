import zipfile
import io
import json
from datetime import datetime, timezone
from typing import Optional, List
from uuid import UUID
from sqlmodel import Session
from fastapi import HTTPException, status

from app.services.tx_command_service import TxCommandService
from app.services.rx_command_service import RxCommandService
from app.repositories import tx_command_repo, rx_command_repo
from app.schemas.tx_command import TxCommandCreateWithPayloads, TxCommandReadWithPayloads
from app.schemas.rx_command import RxCommandCreate, RxCommandRead
from app.ecu.protocol.rx_registry import rx_registry


class SyncService:
    @staticmethod
    def create_export_zip(db: Session, tx_ids: Optional[str] = None, rx_ids: Optional[str] = None) -> io.BytesIO:
        tx_commands = TxCommandService.get_all_full(db)
        if tx_ids:
            try:
                target_tx = {UUID(i.strip()) for i in tx_ids.split(",") if i.strip()}
                tx_commands = [c for c in tx_commands if c.id in target_tx]
            except ValueError:
                pass # Ignore invalid UUIDs

        rx_commands = RxCommandService.get_all_full(db)
        if rx_ids:
            try:
                target_rx = {UUID(i.strip()) for i in rx_ids.split(",") if i.strip()}
                rx_commands = [c for c in rx_commands if c.id in target_rx]
            except ValueError:
                pass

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
    def process_import_zip(db: Session, zip_bytes: bytes):
        try:
            zip_buffer = io.BytesIO(zip_bytes)
            with zipfile.ZipFile(zip_buffer, "r") as zip_file:
                if "metadata.json" not in zip_file.namelist():
                    raise HTTPException(status_code=400, detail="Invalid package: metadata.json missing.")

                metadata_bytes = zip_file.read("metadata.json")
                metadata = json.loads(metadata_bytes.decode("utf-8"))

                if metadata.get("package_type") != "ecu_commands_sync":
                    raise HTTPException(status_code=400, detail="Invalid package type.")

                manifest = metadata.get("manifest", {})
                tx_paths = manifest.get("tx_commands", [])
                rx_paths = manifest.get("rx_commands", [])
                
                parsed_tx_commands = []
                parsed_rx_commands = []

                for path in tx_paths:
                    if path not in zip_file.namelist():
                        raise HTTPException(status_code=400, detail=f"Missing file declared in manifest: {path}")
                    file_bytes = zip_file.read(path)
                    data = json.loads(file_bytes.decode("utf-8"))
                    
                    command_id = UUID(data["id"])
                    existing = tx_command_repo.get_tx_command_by_id(db, command_id)
                    if existing:
                        raise HTTPException(status_code=409, detail=f"TX Command conflict: {command_id} already exists.")
                    
                    # Validate schema and business rules
                    parsed_tx = TxCommandCreateWithPayloads(**data)
                    from app.validators.tx_command_validator import TxCommandValidator
                    TxCommandValidator.validate_unique_payload_names(parsed_tx.payloads)
                    TxCommandValidator.validate_payload_options(parsed_tx.payloads)

                    parsed_tx_commands.append(data)

                for path in rx_paths:
                    if path not in zip_file.namelist():
                        raise HTTPException(status_code=400, detail=f"Missing file declared in manifest: {path}")
                    file_bytes = zip_file.read(path)
                    data = json.loads(file_bytes.decode("utf-8"))
                    
                    command_id = UUID(data["id"])
                    existing = rx_command_repo.get_rx_command_by_id(db, command_id)
                    if existing:
                        raise HTTPException(status_code=409, detail=f"RX Command conflict: {command_id} already exists.")
                        
                    # Validate schema and business rules
                    parsed_rx = RxCommandCreate(**data)
                    from app.validators.rx_command_validator import RxCommandValidator
                    RxCommandValidator.validate_command(parsed_rx)

                    parsed_rx_commands.append(data)

                # If no conflicts, proceed to insert
                for data in parsed_tx_commands:
                    payloads_data = data.pop("payloads", [])
                    # We pass data (which includes id) directly to repo
                    tx_command_repo.create_tx_command_full(db, data, payloads_data)
                    
                for data in parsed_rx_commands:
                    payloads_data = data.pop("payloads", [])
                    created = rx_command_repo.create_rx_command_full(db, data, payloads_data)
                    rx_registry.sync_command(created)

        except zipfile.BadZipFile:
            raise HTTPException(status_code=400, detail="Invalid zip file.")
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON in zip package.")
