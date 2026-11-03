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


def test_get_tags_is_empty_with_no_commands(client_with_db):
    res = client_with_db.get("/api/v1/tags/")

    assert res.status_code == 200
    assert res.json() == []


def test_get_tags_merges_distinct_tx_and_rx_tags(client_with_db):
    client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 1, "name": "Ping", "tags": "work,hard", "payloads": []},
    )
    client_with_db.post(
        "/api/v1/tx-commands/",
        json={"opcode": 2, "name": "Pong", "tags": "home,always", "payloads": []},
    )
    client_with_db.post(
        "/api/v1/rx-commands/",
        json={
            "opcode": 1,
            "name": "Rx1",
            "tags": "home,normal",
            "payloads": [{"name": "status", "type": "INPUT", "size": 1, "options": []}],
        },
    )

    res = client_with_db.get("/api/v1/tags/")

    assert res.status_code == 200
    assert res.json() == ["always", "hard", "home", "normal", "work"]
