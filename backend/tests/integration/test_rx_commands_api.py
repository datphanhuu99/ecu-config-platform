import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.session import get_session
from app.ecu_communication.dispatcher.rx_registry import rx_registry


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


def test_list_pagination_bounds(client_with_db):
    """Validate limit/offset bounds before touching the service layer."""
    res = client_with_db.get("/api/v1/rx-commands/")
    assert res.status_code == 200
    assert res.json() == []

    res = client_with_db.get("/api/v1/rx-commands/?limit=10000")
    assert res.status_code == 422

    res = client_with_db.get("/api/v1/rx-commands/?limit=0")
    assert res.status_code == 422

    res = client_with_db.get("/api/v1/rx-commands/?offset=-1")
    assert res.status_code == 422


def test_rx_command_crud_api_lifecycle(client_with_db):
    # 1. Create a command with 4 levels
    payload = {
        "opcode": 0x1B,
        "name": "BatteryStatus",
        "description": "Báo cáo dung lượng và trạng thái pin",
        "payloads": [
            {
                "name": "Voltage",
                "type": "INPUT",
                "size": 2,
                "description": "Điện áp (mV)",
                "options": []
            },
            {
                "name": "BatteryFlags",
                "type": "SELECT",
                "description": "Cờ pin",
                "options": [
                    {
                        "name": "StatusByte",
                        "size": 1,
                        "bits": [
                            {"name": "Charging", "start_bit": 0},
                            {"name": "Full", "start_bit": 1}
                        ]
                    }
                ]
            }
        ]
    }

    res = client_with_db.post("/api/v1/rx-commands/", json=payload)
    assert res.status_code == 201
    created_cmd = res.json()
    cmd_id = created_cmd["id"]
    assert created_cmd["opcode"] == 0x1B
    assert created_cmd["name"] == "BatteryStatus"
    assert len(created_cmd["payloads"]) == 2
    assert len(created_cmd["payloads"][1]["options"][0]["bits"]) == 2

    # Verify that in-memory rx_registry got synced immediately
    matched, warning = rx_registry.find_command(0x1B, data_len=3)
    assert matched is not None
    assert str(matched.id) == cmd_id
    assert warning is None

    # 2. Get list of commands
    res_list = client_with_db.get("/api/v1/rx-commands/")
    assert res_list.status_code == 200
    items = res_list.json()
    assert any(c["id"] == cmd_id for c in items)

    # 3. Get command detail by ID
    res_detail = client_with_db.get(f"/api/v1/rx-commands/{cmd_id}")
    assert res_detail.status_code == 200
    assert res_detail.json()["id"] == cmd_id

    # 4. Update command: Rename Voltage, remove 1 bit from StatusByte
    status_byte_id = created_cmd["payloads"][1]["options"][0]["id"]
    charging_bit_id = created_cmd["payloads"][1]["options"][0]["bits"][0]["id"]

    updated_payload = {
        "opcode": 0x1B,
        "name": "BatteryStatusV2",
        "description": "Phiên bản mới",
        "payloads": [
            {
                "id": created_cmd["payloads"][0]["id"],
                "name": "VoltageMilliVolts",
                "type": "INPUT",
                "size": 2,
                "options": []
            },
            {
                "id": created_cmd["payloads"][1]["id"],
                "name": "BatteryFlags",
                "type": "SELECT",
                "options": [
                    {
                        "id": status_byte_id,
                        "name": "StatusByte",
                        "size": 1,
                        "bits": [
                            # Only Charging bit is kept, Full bit is omitted
                            {"id": charging_bit_id, "name": "Charging", "start_bit": 0}
                        ]
                    }
                ]
            }
        ]
    }

    res_update = client_with_db.put(f"/api/v1/rx-commands/{cmd_id}", json=updated_payload)
    assert res_update.status_code == 200
    updated_data = res_update.json()
    assert updated_data["name"] == "BatteryStatusV2"
    assert updated_data["payloads"][0]["name"] == "VoltageMilliVolts"
    # Omitted bit 'Full' should be deleted
    assert len(updated_data["payloads"][1]["options"][0]["bits"]) == 1

    # 5. Delete command
    res_delete = client_with_db.delete(f"/api/v1/rx-commands/{cmd_id}")
    assert res_delete.status_code == 204
    assert res_delete.content == b""

    # Confirm 404 on get
    res_get_deleted = client_with_db.get(f"/api/v1/rx-commands/{cmd_id}")
    assert res_get_deleted.status_code == 404

    # Confirm removed from rx_registry cache
    matched_after, _ = rx_registry.find_command(0x1B, data_len=3)
    assert matched_after is None


def test_create_normalizes_tags(client_with_db):
    created = client_with_db.post(
        "/api/v1/rx-commands/",
        json={
            "opcode": 1,
            "name": "Rx1",
            "tags": " Home, Normal ,home,",
            "payloads": [{"name": "status", "type": "INPUT", "size": 1, "options": []}],
        },
    )

    assert created.status_code == 201
    assert created.json()["tags"] == "home,normal"


def _create_rx(client, opcode):
    res = client.post(
        "/api/v1/rx-commands/",
        json={
            "opcode": opcode,
            "name": f"Rx{opcode}",
            "payloads": [{"name": "status", "type": "INPUT", "size": 1, "options": []}],
        },
    )
    assert res.status_code == 201
    return res.json()["id"]


def test_bulk_delete_removes_commands_and_registry_entries(client_with_db):
    ids = [_create_rx(client_with_db, op) for op in (0x10, 0x11, 0x12)]

    res = client_with_db.post("/api/v1/rx-commands/bulk-delete", json={"ids": ids[:2]})

    assert res.status_code == 204
    for id in ids[:2]:
        assert client_with_db.get(f"/api/v1/rx-commands/{id}").status_code == 404
    assert client_with_db.get(f"/api/v1/rx-commands/{ids[2]}").status_code == 200

    assert rx_registry.find_command(0x10, 1)[0] is None
    assert rx_registry.find_command(0x11, 1)[0] is None
    assert rx_registry.find_command(0x12, 1)[0] is not None


def test_bulk_delete_with_unknown_id_keeps_db_and_registry(client_with_db):
    id = _create_rx(client_with_db, 0x10)

    res = client_with_db.post(
        "/api/v1/rx-commands/bulk-delete",
        json={"ids": [id, "00000000-0000-0000-0000-000000000000"]},
    )

    assert res.status_code == 404
    assert client_with_db.get(f"/api/v1/rx-commands/{id}").status_code == 200
    assert rx_registry.find_command(0x10, 1)[0] is not None


def test_bulk_delete_rejects_empty_ids_with_422(client_with_db):
    assert client_with_db.post("/api/v1/rx-commands/bulk-delete", json={"ids": []}).status_code == 422
