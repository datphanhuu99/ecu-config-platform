import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

from app.db.session import get_session
from app.ecu_communication.dispatcher.rx_registry import rx_registry
from app.main import app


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


def test_list_pagination_bounds(client_with_db):
    """Validate limit/offset bounds before touching the service layer."""
    res = client_with_db.get("/api/v1/tx-commands/")
    assert res.status_code == 200
    assert res.json() == []

    res = client_with_db.get("/api/v1/tx-commands/?limit=10000")
    assert res.status_code == 422

    res = client_with_db.get("/api/v1/tx-commands/?limit=0")
    assert res.status_code == 422

    res = client_with_db.get("/api/v1/tx-commands/?offset=-1")
    assert res.status_code == 422


def test_delete_returns_204_then_404(client_with_db):
    created = client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 1, "name": "Ping", "payloads": []},
    )
    id = created.json()["id"]

    res = client_with_db.delete(f"/api/v1/tx-commands/{id}")
    assert res.status_code == 204
    assert res.content == b""

    assert client_with_db.delete(f"/api/v1/tx-commands/{id}").status_code == 404


def test_openapi_declares_response_models(client_with_db):
    spec = client_with_db.get("/openapi.json").json()

    def response_schema(path, method):
        content = spec["paths"][path][method]["responses"]["200"]["content"]["application/json"]
        return content["schema"]

    for path in ("/api/v1/ecu/connect", "/api/v1/ecu/disconnect", "/api/v1/sync/import"):
        assert "$ref" in response_schema(path, "post")
    assert "$ref" in response_schema("/api/v1/ecu/{id}/send", "post")


def _create_tx(client, opcode):
    res = client.post("/api/v1/tx-commands/", json={"opcode": opcode, "name": f"Cmd{opcode}", "payloads": []})
    return res.json()["id"]


def test_create_normalizes_tags(client_with_db):
    created = client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 1, "name": "Ping", "tags": " Work, Hard ,work,", "payloads": []},
    )

    assert created.status_code == 201
    assert created.json()["tags"] == "work,hard"


def test_bulk_delete_removes_all_given_commands(client_with_db):
    ids = [_create_tx(client_with_db, op) for op in (1, 2, 3)]

    res = client_with_db.post("/api/v1/tx-commands/bulk-delete", json={"ids": ids[:2]})

    assert res.status_code == 204
    assert res.content == b""
    remaining = [c["id"] for c in client_with_db.get("/api/v1/tx-commands/").json()]
    assert remaining == [ids[2]]


def test_bulk_delete_with_unknown_id_deletes_nothing(client_with_db):
    id = _create_tx(client_with_db, 1)
    unknown = "00000000-0000-0000-0000-000000000000"

    res = client_with_db.post("/api/v1/tx-commands/bulk-delete", json={"ids": [id, unknown]})

    assert res.status_code == 404
    assert unknown in res.json()["detail"]
    assert client_with_db.get(f"/api/v1/tx-commands/{id}").status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {"ids": []},
        {"ids": ["not-a-uuid"]},
        {"ids": ["00000000-0000-0000-0000-000000000001"] * 2},
        {},
    ],
)
def test_bulk_delete_rejects_bad_body_with_422(client_with_db, body):
    assert client_with_db.post("/api/v1/tx-commands/bulk-delete", json=body).status_code == 422
