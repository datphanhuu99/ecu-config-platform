import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

from app.db.session import get_session
from app.ecu_communication.protocol.rx_registry import rx_registry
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
