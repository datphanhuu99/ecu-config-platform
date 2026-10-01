import io
import zipfile

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlalchemy.pool import StaticPool
from starlette.datastructures import UploadFile

from app.main import app
from app.db.session import get_session
from app.ecu.protocol.rx_registry import rx_registry
import app.api.v1.routes.commands_sync as sync_route
import app.services.sync_service as sync_service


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
