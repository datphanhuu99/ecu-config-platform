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
from app.ecu_communication.dispatcher.rx_registry import rx_registry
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
    assert res.json() == {"success": True, "message": "Import successful."}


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


def test_import_rejects_tx_conflict_id(client_with_db):
    existing = client_with_db.post(
        "/api/v1/tx-commands/",
        json={
            "opcode": 0x10,
            "name": "ExistingTx",
            "description": "already in db",
            "payloads": [],
        },
    )
    assert existing.status_code == 201
    existing_id = existing.json()["id"]

    import_payload = {
        "id": existing_id,
        "opcode": 0x11,
        "name": "IncomingTx",
        "description": "should conflict",
        "payloads": [],
    }

    res = client_with_db.post(
        "/api/v1/sync/import",
        files={"file": ("payload.zip", _make_import_zip_bytes(tx_commands=[import_payload]), "application/zip")},
    )

    assert res.status_code == 409
    assert str(existing_id) in res.json()["detail"]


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

    package = client_with_db.get("/api/v1/sync/export").content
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

    assert len(_export_manifest(client_with_db)["tx_commands"]) == 2

    manifest = _export_manifest(client_with_db, f"?tx_ids={ids[0]}")
    assert manifest["tx_commands"] == [f"tx-command-data/{ids[0]}.json"]


def test_export_rejects_invalid_uuid(client_with_db):
    res = client_with_db.get("/api/v1/sync/export?tx_ids=not-a-uuid")

    assert res.status_code == 422
