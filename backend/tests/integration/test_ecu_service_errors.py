import pytest
import serial
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

import app.services.ecu.ecu_service as ecu_service
from app.db.session import get_session
from app.ecu_communication.dispatcher.rx_registry import rx_registry
from app.core.exceptions import UartConnectError, UartError, UartNotConnectedError, UartWriteError
from app.ecu_communication.transport.uart_client import UartClient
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


class _FakeUart:
    def __init__(self, error):
        self._error = error

    def get_ports(self):
        raise self._error

    def connect(self, port, baudrate):
        raise self._error

    def disconnect(self):
        raise self._error

    def send_frame(self, data):
        raise self._error


def _create_tx_command(client):
    res = client.post(
        "/api/v1/tx-commands/",
        json={
            "opcode": 1,
            "name": "Ping",
            "payloads": [{"name": "Value", "type": "INPUT", "size": 1}],
        },
    )
    assert res.status_code == 201
    return res.json()["id"]


def test_uart_client_connect_with_invalid_baudrate_raises_connect_error():
    client = UartClient()

    with pytest.raises(UartConnectError):
        client.connect("COM_DOES_NOT_EXIST", -1)

    assert client.error_count == 1


def test_uart_client_send_frame_when_disconnected_raises_not_connected():
    with pytest.raises(UartNotConnectedError):
        UartClient().send_frame(b"\x00")


def test_uart_client_write_failure_raises_write_error_and_logs_stack(caplog):
    class _BrokenSerial:
        is_open = True

        def write(self, data):
            raise serial.SerialException("device reset")

    client = UartClient()
    client.serial_conn = _BrokenSerial()

    with caplog.at_level("ERROR"), pytest.raises(UartWriteError):
        client.send_frame(b"\x00")

    assert client.error_count == 1
    assert any(record.exc_info for record in caplog.records)


def test_send_when_disconnected_returns_409_with_specific_message(client_with_db):
    command_id = _create_tx_command(client_with_db)

    res = client_with_db.post(f"/api/v1/ecu/{command_id}/send", json={"payload": {"Value": 1}})

    assert res.status_code == 409
    assert "not connected" in res.json()["detail"]


def test_send_write_failure_returns_500(client_with_db, monkeypatch):
    command_id = _create_tx_command(client_with_db)
    monkeypatch.setattr(ecu_service, "uart_manager", _FakeUart(UartWriteError("device reset")))

    res = client_with_db.post(f"/api/v1/ecu/{command_id}/send", json={"payload": {"Value": 1}})

    assert res.status_code == 500
    assert "device reset" in res.json()["detail"]


def test_connect_failure_returns_400(client_with_db, monkeypatch):
    monkeypatch.setattr(ecu_service, "uart_manager", _FakeUart(UartConnectError("no such port")))

    res = client_with_db.post("/api/v1/ecu/connect", json={"port": "COM99", "baudrate": 115200})

    assert res.status_code == 400
    assert "no such port" in res.json()["detail"]


def test_ports_failure_returns_500_and_logs_exception(client_with_db, monkeypatch, caplog):
    monkeypatch.setattr(ecu_service, "uart_manager", _FakeUart(UartError("enumeration failed")))

    with caplog.at_level("ERROR"):
        res = client_with_db.get("/api/v1/ecu/ports")

    assert res.status_code == 500
    assert any(record.exc_info for record in caplog.records)


def test_unexpected_error_is_not_swallowed(client_with_db, monkeypatch):
    monkeypatch.setattr(ecu_service, "uart_manager", _FakeUart(RuntimeError("bug")))

    with TestClient(app, raise_server_exceptions=True) as raw_client:
        with pytest.raises(RuntimeError):
            raw_client.get("/api/v1/ecu/ports")
