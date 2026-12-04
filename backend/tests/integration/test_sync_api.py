import io
import json
import zipfile

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlalchemy.pool import StaticPool
from starlette.datastructures import UploadFile

from app.main import app
from app.db.session import get_session
from app.ecu_traffic.dispatcher.rx_registry import rx_registry
import app.api.v1.routes.commands_sync as sync_route
import app.services.sync.sync_service as sync_service


@pytest.fixture
def client_with_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def override_get_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    rx_registry.clear()

    with TestClient(app) as client:
        rx_registry.clear()
        yield client

    app.dependency_overrides.clear()
    rx_registry.clear()


def _make_valid_zip_bytes() -> bytes:
    """Build the smallest ZIP the route guards accept so we can isolate route-layer behaviour."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "metadata.json",
            '{"version":"1.0","package_type":"ecu_commands_sync","manifest":{"tx_commands":[],"rx_commands":[]}}',
        )
    return buf.getvalue()


def _make_import_zip_bytes(*, tx_commands=None, rx_commands=None) -> bytes:
    tx_commands = tx_commands or []
    rx_commands = rx_commands or []

    metadata = {
        "version": "1.0",
        "package_type": "ecu_commands_sync",
        "manifest": {"tx_commands": [], "rx_commands": []},
    }

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, command in enumerate(tx_commands, start=1):
            path = f"tx-command-data/{idx}.json"
            zf.writestr(path, json.dumps(command))
            metadata["manifest"]["tx_commands"].append(path)

        for idx, command in enumerate(rx_commands, start=1):
            path = f"rx-command-data/{idx}.json"
            zf.writestr(path, json.dumps(command))
            metadata["manifest"]["rx_commands"].append(path)

        zf.writestr("metadata.json", json.dumps(metadata))

    return buf.getvalue()


def test_import_rejects_non_zip_extension(client_with_db):
    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.txt", b"not a zip", "application/zip")},
    )
    assert res.status_code == 400
    assert "zip" in res.json()["detail"].lower()


def test_import_rejects_missing_filename(client_with_db):
    upload = UploadFile(file=io.BytesIO(_make_valid_zip_bytes()), filename=None)
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as db:
        with pytest.raises(HTTPException) as exc:
            sync_route.import_commands(file=upload, db=db)
    assert exc.value.status_code == 400
    assert "zip" in exc.value.detail.lower()


def test_import_rejects_wrong_content_type(client_with_db):
    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", b"irrelevant", "text/plain")},
    )
    assert res.status_code == 400
    assert "content type" in res.json()["detail"].lower()


def test_import_rejects_oversize_body(client_with_db, monkeypatch):
    monkeypatch.setattr(sync_route, "MAX_UPLOAD_BYTES", 1024)
    oversized = b"\x00" * 2048
    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", oversized, "application/zip")},
    )
    assert res.status_code == 413
    assert "exceeds" in res.json()["detail"].lower()


def test_import_route_guards_pass_through_to_service(client_with_db):
    """Happy-path shape: a well-formed empty-manifest ZIP should reach the service and succeed."""
    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", _make_valid_zip_bytes(), "application/zip")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["message"] == "Import successful."
    assert body["entries"] == []
    assert "imported_at" in body


def test_import_rejects_zip_bomb(client_with_db, monkeypatch):
    """Service must refuse ZIPs whose declared uncompressed total exceeds the cap."""
    monkeypatch.setattr(sync_service, "MAX_UNCOMPRESSED_BYTES", 128)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("metadata.json", "x" * 512)
    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", buf.getvalue(), "application/zip")},
    )
    assert res.status_code == 400
    assert "uncompressed" in res.json()["detail"].lower()


def test_import_rejects_missing_tx_command_id(client_with_db):
    payload = {
        "opcode": 1,
        "name": "NoIdTx",
        "description": "missing id",
        "payloads": [],
    }

    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=[payload]), "application/zip")},
    )

    assert res.status_code == 400
    assert "missing required field 'id'" in res.json()["detail"].lower()


def test_import_rejects_invalid_rx_command_id_uuid(client_with_db):
    payload = {
        "id": "not-a-uuid",
        "opcode": 0x1A,
        "name": "BadIdRx",
        "description": "invalid uuid",
        "payloads": [],
    }

    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", _make_import_zip_bytes(rx_commands=[payload]), "application/zip")},
    )

    assert res.status_code == 400
    assert "invalid uuid" in res.json()["detail"].lower()


def test_import_with_existing_tx_id_overwrites_in_place(client_with_db):
    existing = client_with_db.post(
        "/api/v1/tx-commands/",
        json={
            "opcode": 0x10,
            "name": "ExistingTx",
            "description": "before import",
            "payloads": [{"name": "old_field", "size": 1, "type": "INPUT", "value": "1"}],
        },
    )
    assert existing.status_code == 201
    existing_id = existing.json()["id"]

    import_payload = {
        "id": existing_id,
        "opcode": 0x11,
        "name": "IncomingTx",
        "description": "after import",
        "payloads": [{"name": "new_field", "size": 2, "type": "INPUT", "value": "9"}],
    }

    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=[import_payload]), "application/zip")},
    )

    assert res.status_code == 200, res.text
    assert res.json()["entries"] == [
        {"kind": "TX", "action": "updated", "id": existing_id, "opcode": 0x11, "name": "IncomingTx"}
    ]

    updated = client_with_db.get(f"/api/v1/tx-commands/{existing_id}").json()
    assert updated["id"] == existing_id
    assert updated["opcode"] == 0x11
    assert updated["name"] == "IncomingTx"
    assert [p["name"] for p in updated["payloads"]] == ["new_field"]

    # Only one TX command in the DB: the id was reused, nothing got duplicated.
    assert len(client_with_db.get("/api/v1/tx-commands/").json()) == 1


@pytest.mark.parametrize("kind", ["tx", "rx"])
def test_import_rejects_duplicate_id_inside_package(client_with_db, kind):
    duplicate_id = "11111111-1111-1111-1111-111111111111"
    commands = [
        {"id": duplicate_id, "opcode": 0x20, "name": "First", "payloads": []},
        {"id": duplicate_id, "opcode": 0x21, "name": "Second", "payloads": []},
    ]

    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", _make_import_zip_bytes(**{f"{kind}_commands": commands}), "application/zip")},
    )

    assert res.status_code == 400
    assert duplicate_id in res.json()["detail"]
    assert client_with_db.get(f"/api/v1/{kind}-commands/").json() == []


def test_import_with_existing_rx_id_overwrites_and_resyncs_registry(client_with_db):
    existing = client_with_db.post(
        "/api/v1/rx-commands/",
        json={
            "opcode": 0x50,
            "name": "OldRx",
            "payloads": [{"name": "old_field", "type": "INPUT", "size": 1, "options": []}],
        },
    )
    assert existing.status_code == 201
    existing_id = existing.json()["id"]

    import_payload = {
        "id": existing_id,
        "opcode": 0x51,
        "name": "NewRx",
        "payloads": [{"name": "new_field", "type": "INPUT", "size": 2, "options": []}],
    }

    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", _make_import_zip_bytes(rx_commands=[import_payload]), "application/zip")},
    )

    assert res.status_code == 200, res.text

    updated = client_with_db.get(f"/api/v1/rx-commands/{existing_id}").json()
    assert updated["opcode"] == 0x51
    assert updated["name"] == "NewRx"

    # The stale opcode (old 0x50) must no longer dispatch, and the new one must.
    assert rx_registry.find_command(0x50, 1)[0] is None
    assert rx_registry.find_command(0x51, 2)[0] is not None


def test_import_creates_and_updates_in_the_same_package(client_with_db):
    existing = client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 0x10, "name": "OldTx", "payloads": []},
    )
    existing_id = existing.json()["id"]

    commands = [
        {"id": existing_id, "opcode": 0x11, "name": "UpdatedTx", "payloads": []},
        {"id": "22222222-2222-2222-2222-222222222222", "opcode": 0x12, "name": "BrandNewTx", "payloads": []},
    ]

    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=commands), "application/zip")},
    )

    assert res.status_code == 200, res.text
    names = {c["name"] for c in client_with_db.get("/api/v1/tx-commands/").json()}
    assert names == {"UpdatedTx", "BrandNewTx"}

    actions_by_name = {e["name"]: e["action"] for e in res.json()["entries"]}
    assert actions_by_name == {"UpdatedTx": "updated", "BrandNewTx": "created"}


def test_import_still_atomic_on_in_package_duplicate(client_with_db):
    existing = client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 0x10, "name": "OldTx", "payloads": []},
    )
    existing_id = existing.json()["id"]

    commands = [
        {"id": existing_id, "opcode": 0x11, "name": "First", "payloads": []},
        {"id": existing_id, "opcode": 0x12, "name": "Second", "payloads": []},
    ]

    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=commands), "application/zip")},
    )

    assert res.status_code == 400
    # Untouched: the duplicate-in-package check runs before any write.
    assert client_with_db.get(f"/api/v1/tx-commands/{existing_id}").json()["name"] == "OldTx"


def test_export_then_import_restores_payloads(client_with_db):
    tx = client_with_db.post("/api/v1/tx-commands/", json={
        "opcode": 0x30,
        "name": "SetIdle",
        "payloads": [
            {"name": "rpm", "size": 2, "type": "INPUT", "value": "800"},
            {"name": "mode", "size": 1, "type": "SELECT", "options": [
                {"name": "Eco", "value": "0"},
                {"name": "Sport", "value": "1"},
            ]},
        ],
    })
    rx = client_with_db.post("/api/v1/rx-commands/", json={
        "opcode": 0xA0,
        "name": "Battery",
        "payloads": [
            {"name": "Voltage", "type": "INPUT", "size": 2, "options": []},
            {"name": "Flags", "type": "SELECT", "options": [
                {"name": "StatusByte", "size": 1, "bits": [{"name": "Charging", "start_bit": 0}]},
            ]},
        ],
    })
    assert tx.status_code == 201 and rx.status_code == 201
    tx_before = client_with_db.get(f"/api/v1/tx-commands/{tx.json()['id']}").json()
    rx_before = client_with_db.get(f"/api/v1/rx-commands/{rx.json()['id']}").json()

    package = client_with_db.get(
        f"/api/v1/sync/export?tx_ids={tx_before['id']}&rx_ids={rx_before['id']}"
    ).content
    client_with_db.delete(f"/api/v1/tx-commands/{tx_before['id']}")
    client_with_db.delete(f"/api/v1/rx-commands/{rx_before['id']}")

    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("export.zip", package, "application/zip")},
    )

    assert res.status_code == 200, res.text
    assert client_with_db.get(f"/api/v1/tx-commands/{tx_before['id']}").json() == tx_before
    assert client_with_db.get(f"/api/v1/rx-commands/{rx_before['id']}").json() == rx_before


def _export_manifest(client, query=""):
    res = client.get(f"/api/v1/sync/export{query}")
    assert res.status_code == 200
    with zipfile.ZipFile(io.BytesIO(res.content)) as zf:
        return json.loads(zf.read("metadata.json"))["manifest"]


def test_export_filters_by_repeated_uuid_params(client_with_db):
    ids = []
    for opcode in (1, 2):
        created = client_with_db.post(
            "/api/v1/tx-commands/",
            json={"opcode": opcode, "name": f"Tx{opcode}", "payloads": []},
        )
        ids.append(created.json()["id"])

    assert len(_export_manifest(client_with_db, f"?tx_ids={ids[0]}&tx_ids={ids[1]}")["tx_commands"]) == 2

    manifest = _export_manifest(client_with_db, f"?tx_ids={ids[0]}")
    assert manifest["tx_commands"] == [f"tx-command-data/{ids[0]}.json"]


def test_export_rejects_invalid_uuid(client_with_db):
    res = client_with_db.get("/api/v1/sync/export?tx_ids=not-a-uuid")

    assert res.status_code == 422


def test_import_invalid_rx_prevents_valid_tx_write(client_with_db):
    tx_commands = [
        {
            "id": "33333333-3333-3333-3333-333333333333",
            "opcode": 0x40,
            "name": "ValidTxInMixedPackage",
            "payloads": [{"name": "rpm", "size": 1, "type": "INPUT", "value": "10"}],
        }
    ]
    # Invalid RX command: SELECT payload with empty options list
    rx_commands = [
        {
            "id": "44444444-4444-4444-4444-444444444444",
            "opcode": 0x41,
            "name": "InvalidRxSelectEmpty",
            "payloads": [{"name": "flags", "type": "SELECT", "options": []}],
        }
    ]

    res = client_with_db.post(
        "/api/v1/sync/import",
        files={
            "file": (
                "payload.zip",
                _make_import_zip_bytes(tx_commands=tx_commands, rx_commands=rx_commands),
                "application/zip",
            )
        },
    )

    assert res.status_code == 400
    assert client_with_db.get("/api/v1/tx-commands/").json() == []
    assert client_with_db.get("/api/v1/rx-commands/").json() == []


def test_export_rejects_empty_tx_and_rx_ids_with_400(client_with_db):
    res = client_with_db.get("/api/v1/sync/export")
    assert res.status_code == 400
    assert "at least one" in res.json()["detail"].lower()


@pytest.mark.parametrize("param", ["tx_ids", "rx_ids"])
def test_export_unknown_id_returns_404(client_with_db, param):
    unknown = "00000000-0000-0000-0000-000000000000"
    res = client_with_db.get(f"/api/v1/sync/export?{param}={unknown}")
    assert res.status_code == 404
    assert unknown in res.json()["detail"]


def test_check_import_reports_new_command_as_create(client_with_db):
    new_id = "55555555-5555-5555-5555-555555555555"
    tx_commands = [{"id": new_id, "opcode": 0x60, "name": "BrandNewTx", "payloads": []}]

    res = client_with_db.post(
        "/api/v1/sync/import/check",
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=tx_commands), "application/zip")},
    )

    assert res.status_code == 200, res.text
    assert res.json()["entries"] == [
        {
            "kind": "TX",
            "action": "create",
            "id": new_id,
            "opcode": 0x60,
            "name": "BrandNewTx",
            "existing_name": None,
            "existing_opcode": None,
            "field_changes": [],
            "payload_changes": [],
        }
    ]
    # Preview must not write anything.
    assert client_with_db.get("/api/v1/tx-commands/").json() == []


def test_check_import_reports_existing_id_as_conflict_with_current_values(client_with_db):
    existing = client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 0x10, "name": "ExistingTx", "payloads": []},
    )
    existing_id = existing.json()["id"]

    import_payload = {"id": existing_id, "opcode": 0x11, "name": "IncomingTx", "payloads": []}

    res = client_with_db.post(
        "/api/v1/sync/import/check",
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=[import_payload]), "application/zip")},
    )

    assert res.status_code == 200, res.text
    assert res.json()["entries"] == [
        {
            "kind": "TX",
            "action": "conflict",
            "id": existing_id,
            "opcode": 0x11,
            "name": "IncomingTx",
            "existing_name": "ExistingTx",
            "existing_opcode": 0x10,
            "field_changes": [
                {"field": "opcode", "old": 0x10, "new": 0x11},
                {"field": "name", "old": "ExistingTx", "new": "IncomingTx"},
            ],
            "payload_changes": [],
        }
    ]
    # Still a dry run: the existing command must be untouched.
    assert client_with_db.get(f"/api/v1/tx-commands/{existing_id}").json()["name"] == "ExistingTx"


def test_check_import_diffs_payload_level_changes(client_with_db):
    """
    Modified/added/removed payloads must each be reported, matched by id so a
    payload carried over from the original export diffs cleanly against the DB.
    """
    existing = client_with_db.post(
        "/api/v1/tx-commands/",
        json={
            "opcode": 0x10,
            "name": "ExistingTx",
            "payloads": [
                {"name": "rpm", "size": 1, "type": "INPUT", "value": "10"},
                {"name": "mode", "size": 1, "type": "INPUT", "value": "0"},
            ],
        },
    )
    existing_cmd = client_with_db.get(f"/api/v1/tx-commands/{existing.json()['id']}").json()
    existing_id = existing_cmd["id"]
    rpm_id = existing_cmd["payloads"][0]["id"]
    # "mode" payload (index 1) is intentionally left out of the import package below.

    import_payload = {
        "id": existing_id,
        "opcode": 0x10,
        "name": "ExistingTx",
        "payloads": [
            {"id": rpm_id, "name": "rpm", "size": 2, "type": "INPUT", "value": "20"},
            {"name": "new_field", "size": 1, "type": "INPUT", "value": "1"},
        ],
    }

    res = client_with_db.post(
        "/api/v1/sync/import/check",
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=[import_payload]), "application/zip")},
    )

    assert res.status_code == 200, res.text
    entry = res.json()["entries"][0]
    assert entry["action"] == "conflict"
    assert entry["field_changes"] == []

    changes_by_status = {c["status"]: c for c in entry["payload_changes"]}
    assert changes_by_status.keys() == {"modified", "added", "removed"}

    modified = changes_by_status["modified"]
    assert modified["name"] == "rpm"
    assert modified["existing_name"] is None
    assert {"field": "size", "old": 1, "new": 2} in modified["fields"]
    assert {"field": "value", "old": "10", "new": "20"} in modified["fields"]

    assert changes_by_status["added"]["name"] == "new_field"
    assert changes_by_status["removed"]["name"] == "mode"


def test_check_import_rejects_invalid_package_same_as_import(client_with_db):
    res = client_with_db.post(
        "/api/v1/sync/import/check",
        files={"file": ("payload.zip", b"not a zip", "application/zip")},
    )
    assert res.status_code == 400
    assert "invalid zip" in res.json()["detail"].lower()


def test_import_with_skip_ids_leaves_conflict_untouched(client_with_db):
    existing = client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 0x10, "name": "ExistingTx", "payloads": []},
    )
    existing_id = existing.json()["id"]
    kept_new_id = "66666666-6666-6666-6666-666666666666"

    commands = [
        {"id": existing_id, "opcode": 0x11, "name": "IncomingTx", "payloads": []},
        {"id": kept_new_id, "opcode": 0x12, "name": "BrandNewTx", "payloads": []},
    ]

    res = client_with_db.post(
        "/api/v1/sync/import",
        data={"skip_ids": [existing_id]},
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=commands), "application/zip")},
    )

    assert res.status_code == 200, res.text
    # Skipped conflict: not in the written-entries log, DB value unchanged.
    names = {e["name"] for e in res.json()["entries"]}
    assert names == {"BrandNewTx"}
    assert client_with_db.get(f"/api/v1/tx-commands/{existing_id}").json()["name"] == "ExistingTx"
    assert client_with_db.get(f"/api/v1/tx-commands/{kept_new_id}").json()["name"] == "BrandNewTx"


def test_export_with_ids_queries_by_ids_instead_of_loading_all(client_with_db, monkeypatch):
    from app.repositories import RxCmdRepo, TxCmdRepo

    created = client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 1, "name": "Tx1", "payloads": []},
    )
    tx_id = created.json()["id"]

    def _forbid_get_full_commands(*_args, **_kwargs):
        raise AssertionError("get_full_commands must not be called during export")

    monkeypatch.setattr(TxCmdRepo, "get_full_commands", _forbid_get_full_commands)
    monkeypatch.setattr(RxCmdRepo, "get_full_commands", _forbid_get_full_commands)

    manifest = _export_manifest(client_with_db, f"?tx_ids={tx_id}")
    assert manifest == {
        "tx_commands": [f"tx-command-data/{tx_id}.json"],
        "rx_commands": [],
    }


def test_check_import_diffs_command_tags(client_with_db):
    existing = client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 0x10, "name": "TaggedTx", "tags": "work", "payloads": []},
    )
    existing_id = existing.json()["id"]

    incoming = {
        "id": existing_id,
        "opcode": 0x10,
        "name": "TaggedTx",
        "tags": "work,ecu",
        "payloads": [],
    }
    res = client_with_db.post(
        "/api/v1/sync/import/check",
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=[incoming]), "application/zip")},
    )

    assert res.status_code == 200, res.text
    entry = res.json()["entries"][0]
    assert entry["action"] == "conflict"
    assert entry["field_changes"] == [{"field": "tags", "old": "work", "new": "work,ecu"}]


def test_check_import_ignores_normalized_equivalent_tags(client_with_db):
    existing = client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 0x10, "name": "TaggedTx", "tags": "work,ecu", "payloads": []},
    )
    existing_id = existing.json()["id"]

    incoming = {
        "id": existing_id,
        "opcode": 0x10,
        "name": "TaggedTx",
        "tags": " WORK , ecu, work ",
        "payloads": [],
    }
    res = client_with_db.post(
        "/api/v1/sync/import/check",
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=[incoming]), "application/zip")},
    )

    assert res.status_code == 200, res.text
    entry = res.json()["entries"][0]
    assert entry["action"] == "conflict"
    assert entry["field_changes"] == []
