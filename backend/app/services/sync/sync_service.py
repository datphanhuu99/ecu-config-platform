from datetime import datetime, timezone
import io
import json
from typing import Any, Callable, Literal, Sequence
from uuid import UUID
import zipfile

from pydantic import BaseModel, ValidationError
from sqlmodel import Session

from app.core.config import get_settings
from app.core.exceptions import DomainValidationError, NotFoundError
from app.ecu_communication.dispatcher.rx_registry import rx_registry
from app.repositories import RxCmdRepo, TxCmdRepo
from app.repositories.base_cmd_repo import BaseCmdRepo
from app.schemas.rx_command import RxCommandCreate, RxCommandRead
from app.schemas.sync import ImportEntry, ImportFieldChange, ImportPayloadChange, ImportPreviewEntry
from app.schemas.tx_command import TxCommandCreateWithPayloads, TxCommandReadWithPayloads
from app.services.commands.command_tree_builder import (
    apply_rx_update,
    apply_tx_update,
    build_rx_command,
    build_tx_command,
)
from app.utils.nested_sync import split_command_payload
from app.validators import RxCmdValidator, TxCmdValidator
from app.validators.base_cmd_validator import BaseCmdValidator

# Module-level so tests can monkey-patch without clearing the Settings cache.
MAX_UNCOMPRESSED_BYTES = get_settings().max_uncompressed_bytes


class SyncService:
    # Package format constants
    _METADATA_FILE = "metadata.json"
    _PACKAGE_VERSION = "1.0"
    _PACKAGE_TYPE = "ecu_commands_sync"

    # Metadata & Manifest JSON keys
    _KEY_VERSION = "version"
    _KEY_EXPORT_DATE = "export_date"
    _KEY_PACKAGE_TYPE = "package_type"
    _KEY_MANIFEST = "manifest"
    _KEY_TX_COMMANDS = "tx_commands"
    _KEY_RX_COMMANDS = "rx_commands"

    # Archive directory prefixes, command kinds & import actions
    _TX_DIR_PREFIX = "tx-command-data"
    _RX_DIR_PREFIX = "rx-command-data"
    _KIND_TX: Literal["TX"] = "TX"
    _KIND_RX: Literal["RX"] = "RX"
    _ACTION_CREATED: Literal["created"] = "created"
    _ACTION_UPDATED: Literal["updated"] = "updated"

    # Preview-diff: which scalar fields are compared, and at what level.
    _COMMAND_DIFF_FIELDS = ["opcode", "name", "description"]
    _TX_PAYLOAD_DIFF_FIELDS = ["name", "size", "description", "type", "value", "sequence"]
    _RX_PAYLOAD_DIFF_FIELDS = ["name", "type", "size", "description", "sequence"]

    @classmethod
    def create_export_zip(cls, db: Session, tx_ids: list[UUID], rx_ids: list[UUID]) -> io.BytesIO:
        if not tx_ids and not rx_ids:
            raise DomainValidationError(
                "At least one TX or RX command ID is required for export."
            )

        tx_commands = cls._fetch_commands_for_export(db, TxCmdRepo, tx_ids, cls._KIND_TX)
        rx_commands = cls._fetch_commands_for_export(db, RxCmdRepo, rx_ids, cls._KIND_RX)

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
            tx_manifest = cls._write_export_entries(
                zip_file, tx_commands, cls._TX_DIR_PREFIX, TxCommandReadWithPayloads
            )
            rx_manifest = cls._write_export_entries(
                zip_file, rx_commands, cls._RX_DIR_PREFIX, RxCommandRead
            )

            metadata = {
                cls._KEY_VERSION: cls._PACKAGE_VERSION,
                cls._KEY_EXPORT_DATE: datetime.now(timezone.utc).isoformat(),
                cls._KEY_PACKAGE_TYPE: cls._PACKAGE_TYPE,
                cls._KEY_MANIFEST: {
                    cls._KEY_TX_COMMANDS: tx_manifest,
                    cls._KEY_RX_COMMANDS: rx_manifest,
                },
            }
            zip_file.writestr(cls._METADATA_FILE, json.dumps(metadata, indent=2))

        zip_buffer.seek(0)
        return zip_buffer

    @classmethod
    def preview_import_zip(cls, db: Session, zip_file_obj) -> list[ImportPreviewEntry]:
        """
        Validate a package and report, per command, whether it is new or its
        id already exists in the DB — without writing anything. For a
        conflict, also diffs the incoming command/payloads against what's
        currently stored. Lets the frontend show exactly what would change
        and let the user accept/skip each overwrite before calling
        `process_import_zip`.
        """
        tx_bulk_data, rx_bulk_data = cls._load_package(zip_file_obj)
        tx_preview = cls._preview_entries(
            db, cls._KIND_TX, tx_bulk_data, TxCmdRepo, TxCommandReadWithPayloads,
            cls._TX_PAYLOAD_DIFF_FIELDS, cls._normalize_tx_options,
        )
        rx_preview = cls._preview_entries(
            db, cls._KIND_RX, rx_bulk_data, RxCmdRepo, RxCommandRead,
            cls._RX_PAYLOAD_DIFF_FIELDS, cls._normalize_rx_options,
        )
        return tx_preview + rx_preview

    @classmethod
    def process_import_zip(
        cls, db: Session, zip_file_obj, skip_ids: set[UUID] | None = None
    ) -> list[ImportEntry]:
        """
        Import a package. A command id already in the DB has its fields and
        payload tree replaced in place — the old command's data is gone, the
        incoming one takes its id. Ids not yet in the DB are created. Ids in
        `skip_ids` (conflicts the user declined to overwrite) are left out of
        the package entirely, as if they had not been included. Still
        all-or-nothing for everything else: nothing is written until every
        remaining entry validates.

        Returns one ImportEntry per command written (TX then RX, package order),
        so the route can hand the caller a log of exactly what the import did.
        """
        skip_ids = skip_ids or set()
        tx_bulk_data, rx_bulk_data = cls._load_package(zip_file_obj)
        if skip_ids:
            tx_bulk_data = [item for item in tx_bulk_data if item[0]["id"] not in skip_ids]
            rx_bulk_data = [item for item in rx_bulk_data if item[0]["id"] not in skip_ids]

        tx_entries = cls._upsert_entries(
            db, cls._KIND_TX, tx_bulk_data, TxCmdRepo, apply_tx_update, build_tx_command
        )
        rx_entries = cls._upsert_entries(
            db, cls._KIND_RX, rx_bulk_data, RxCmdRepo, apply_rx_update, build_rx_command
        )

        # Commit all commands in a single transaction
        db.commit()

        # Sync to in-memory registry only after successful commit
        if rx_entries:
            rx_ids = [entry.id for entry in rx_entries]
            for rx_cmd in RxCmdRepo.get_full_commands_by_ids(db, rx_ids):
                rx_registry.sync_command(rx_cmd)

        return tx_entries + rx_entries

    @classmethod
    def _load_package(
        cls, zip_file_obj
    ) -> tuple[list[tuple[dict, list[dict], dict]], list[tuple[dict, list[dict], dict]]]:
        """Parse and validate a package's TX/RX entries; raises before anything is written."""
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

                namelist = set(zip_file.namelist())
                if cls._METADATA_FILE not in namelist:
                    raise DomainValidationError(
                        f"Invalid package: {cls._METADATA_FILE} missing."
                    )

                metadata_bytes = zip_file.read(cls._METADATA_FILE)
                metadata = json.loads(metadata_bytes.decode("utf-8"))

                if metadata.get(cls._KEY_PACKAGE_TYPE) != cls._PACKAGE_TYPE:
                    raise DomainValidationError("Invalid package type.")

                manifest = metadata.get(cls._KEY_MANIFEST, {})
                tx_paths = manifest.get(cls._KEY_TX_COMMANDS, [])
                rx_paths = manifest.get(cls._KEY_RX_COMMANDS, [])

                tx_bulk_data = cls._parse_and_validate_entries(
                    zip_file, namelist, tx_paths, cls._KIND_TX, TxCommandCreateWithPayloads, TxCmdValidator
                )
                rx_bulk_data = cls._parse_and_validate_entries(
                    zip_file, namelist, rx_paths, cls._KIND_RX, RxCommandCreate, RxCmdValidator
                )

                return tx_bulk_data, rx_bulk_data

        except zipfile.BadZipFile:
            raise DomainValidationError("Invalid zip file.")
        except json.JSONDecodeError:
            raise DomainValidationError("Invalid JSON in zip package.")
        except ValidationError as e:
            raise DomainValidationError(f"Invalid command schema: {e.errors()}")

    @classmethod
    def _preview_entries(
        cls,
        db: Session,
        kind: Literal["TX", "RX"],
        bulk_data: list[tuple[dict, list[dict], dict]],
        repo_cls: type[BaseCmdRepo],
        read_schema_cls: type[BaseModel],
        payload_diff_fields: list[str],
        normalize_options: Callable[[list[dict]], list[dict]],
    ) -> list[ImportPreviewEntry]:
        incoming_ids = [command_data["id"] for command_data, _, _ in bulk_data]
        existing_by_id = (
            {cmd.id: cmd for cmd in repo_cls.get_full_commands_by_ids(db, incoming_ids)}
            if incoming_ids
            else {}
        )

        entries: list[ImportPreviewEntry] = []
        for command_data, _, incoming_full in bulk_data:
            existing = existing_by_id.get(command_data["id"])
            if existing is None:
                entries.append(
                    ImportPreviewEntry(
                        kind=kind,
                        action="create",
                        id=command_data["id"],
                        opcode=command_data["opcode"],
                        name=command_data["name"],
                    )
                )
                continue

            existing_full = read_schema_cls.model_validate(existing, from_attributes=True).model_dump(mode="json")
            field_changes = cls._diff_fields(existing_full, incoming_full, cls._COMMAND_DIFF_FIELDS)
            payload_changes = cls._diff_payloads(
                existing_full.get("payloads", []),
                incoming_full.get("payloads", []),
                payload_diff_fields,
                normalize_options,
            )

            entries.append(
                ImportPreviewEntry(
                    kind=kind,
                    action="conflict",
                    id=command_data["id"],
                    opcode=command_data["opcode"],
                    name=command_data["name"],
                    existing_name=existing.name,
                    existing_opcode=existing.opcode,
                    field_changes=field_changes,
                    payload_changes=payload_changes,
                )
            )
        return entries

    @staticmethod
    def _diff_fields(existing: dict, incoming: dict, fields: list[str]) -> list[ImportFieldChange]:
        return [
            ImportFieldChange(field=field, old=existing.get(field), new=incoming.get(field))
            for field in fields
            if existing.get(field) != incoming.get(field)
        ]

    @classmethod
    def _diff_payloads(
        cls,
        existing_payloads: list[dict],
        incoming_payloads: list[dict],
        scalar_fields: list[str],
        normalize_options: Callable[[list[dict]], list[dict]],
    ) -> list[ImportPayloadChange]:
        """
        Matches payloads by id (the id an incoming payload carries over from a
        previous export of this same command) — a payload with no id match is
        reported as added/removed rather than as a rename, even if it is one.
        """
        existing_by_id = {p["id"]: p for p in existing_payloads if p.get("id") is not None}
        matched_ids: set[str] = set()
        changes: list[ImportPayloadChange] = []

        for incoming in incoming_payloads:
            existing = existing_by_id.get(incoming.get("id"))
            if existing is None:
                changes.append(ImportPayloadChange(status="added", name=incoming["name"]))
                continue

            matched_ids.add(existing["id"])
            fields = cls._diff_fields(existing, incoming, scalar_fields)
            if normalize_options(existing.get("options", [])) != normalize_options(incoming.get("options", [])):
                fields.append(
                    ImportFieldChange(field="options", old=existing.get("options", []), new=incoming.get("options", []))
                )
            if fields:
                changes.append(
                    ImportPayloadChange(
                        status="modified",
                        name=incoming["name"],
                        existing_name=existing["name"] if existing["name"] != incoming["name"] else None,
                        fields=fields,
                    )
                )

        for existing_id, existing in existing_by_id.items():
            if existing_id not in matched_ids:
                changes.append(ImportPayloadChange(status="removed", name=existing["name"]))

        return changes

    @staticmethod
    def _normalize_tx_options(options: list[dict]) -> list[dict]:
        return [{"name": o["name"], "value": o["value"]} for o in options]

    @staticmethod
    def _normalize_rx_options(options: list[dict]) -> list[dict]:
        return [
            {
                "name": o["name"],
                "size": o["size"],
                "bits": [{"name": b["name"], "start_bit": b["start_bit"]} for b in o.get("bits", [])],
            }
            for o in options
        ]

    @staticmethod
    def _fetch_commands_for_export(
        db: Session,
        repo_cls: type[BaseCmdRepo],
        ids: list[UUID],
        kind: Literal["TX", "RX"],
    ) -> list[Any]:
        if not ids:
            return []
        commands = repo_cls.get_full_commands_by_ids(db, ids)
        missing = sorted(set(ids) - {c.id for c in commands}, key=str)
        if missing:
            raise NotFoundError(
                f"{kind} Commands not found: {', '.join(str(i) for i in missing)}"
            )
        return commands

    @staticmethod
    def _write_export_entries(
        zip_file: zipfile.ZipFile,
        commands: Sequence[Any],
        dir_prefix: str,
        schema_cls: type[BaseModel],
    ) -> list[str]:
        manifest_paths: list[str] = []
        for cmd in commands:
            filepath = f"{dir_prefix}/{cmd.id}.json"
            # Use schema to include nested relationships
            validated_cmd = schema_cls.model_validate(cmd, from_attributes=True)
            zip_file.writestr(filepath, validated_cmd.model_dump_json(indent=2))
            manifest_paths.append(filepath)
        return manifest_paths

    @classmethod
    def _parse_and_validate_entries(
        cls,
        zip_file: zipfile.ZipFile,
        namelist: set[str],
        paths: list[str],
        kind: Literal["TX", "RX"],
        schema_cls: type[BaseModel],
        validator_cls: type[BaseCmdValidator],
    ) -> list[tuple[dict, list[dict], dict]]:
        seen_ids: set[UUID] = set()
        bulk_data: list[tuple[dict, list[dict], dict]] = []

        for path in paths:
            if path not in namelist:
                raise DomainValidationError(f"Missing file declared in manifest: {path}")
            file_bytes = zip_file.read(path)
            data = json.loads(file_bytes.decode("utf-8"))
            command_id = cls._extract_required_id(data, path, kind)
            if command_id in seen_ids:
                raise DomainValidationError(f"Duplicate {kind} Command id in package: {command_id}")
            seen_ids.add(command_id)

            parsed_cmd = schema_cls.model_validate(data)
            validator_cls.validate_command(parsed_cmd)
            # Same split as the create endpoint: assigns payload `sequence` from list order.
            command_data, payloads_data = split_command_payload(parsed_cmd)
            command_data["id"] = command_id

            # JSON-mode dump (UUIDs/enums as plain strings) kept only for the
            # preview-time diff against the existing command; `sequence`
            # mirrors the split above so matched payloads compare cleanly.
            incoming_full = parsed_cmd.model_dump(mode="json")
            for idx, p_data in enumerate(incoming_full.get("payloads", [])):
                p_data["sequence"] = idx + 1

            bulk_data.append((command_data, payloads_data, incoming_full))

        return bulk_data

    @classmethod
    def _upsert_entries(
        cls,
        db: Session,
        kind: Literal["TX", "RX"],
        bulk_data: list[tuple[dict, list[dict], dict]],
        repo_cls: type[BaseCmdRepo],
        apply_update_fn: Callable[[Any, dict, list[dict]], None],
        build_command_fn: Callable[[dict, list[dict]], Any],
    ) -> list[ImportEntry]:
        incoming_ids = [command_data["id"] for command_data, _, _ in bulk_data]
        # Fetched with their full tree so apply_*_update's sync_children can
        # diff and cascade-delete payloads/options that the incoming data dropped.
        existing_by_id = (
            {
                cmd.id: cmd
                for cmd in repo_cls.get_full_commands_by_ids(db, incoming_ids)
            }
            if incoming_ids
            else {}
        )

        created_commands = []
        entries: list[ImportEntry] = []

        for command_data, payloads_data, _ in bulk_data:
            existing = existing_by_id.get(command_data["id"])
            if existing is not None:
                apply_update_fn(existing, command_data, payloads_data)
                action = cls._ACTION_UPDATED
            else:
                created_commands.append(build_command_fn(command_data, payloads_data))
                action = cls._ACTION_CREATED

            entries.append(
                ImportEntry(
                    kind=kind,
                    action=action,
                    id=command_data["id"],
                    opcode=command_data["opcode"],
                    name=command_data["name"],
                )
            )

        if created_commands:
            repo_cls.add_commands(db, created_commands)

        return entries

    @staticmethod
    def _extract_required_id(data: dict, path: str, kind: str) -> UUID:
        raw_id = data.get("id")
        if raw_id is None:
            raise DomainValidationError(f"Missing required field 'id' in {kind} entry: {path}")
        try:
            return UUID(str(raw_id))
        except (ValueError, TypeError):
            raise DomainValidationError(f"Invalid UUID in {kind} entry {path}: {raw_id}")
