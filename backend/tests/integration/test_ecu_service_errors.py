import pytest
import serial
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

import app.services.ecu.ecu_service as ecu_service
from app.db.session import get_session
from app.ecu_traffic.dispatcher.rx_registry import rx_registry
from app.core.exceptions import UartConnectError, UartError, UartNotConnectedError, UartWriteError
from app.ecu_traffic.transport.uart_client import UartClient
from app.main import app
from app.ecu_traffic.codec.frame_builder import build_frame
from app.ecu_traffic.streaming.log_buffer import log_buffer
from app.schemas.ecu import RAW_COMMAND_MAX_BYTES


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

    def get_busy_ports(self, exclude_session_id=None):
        return []

    def connect(self, session_id, port, baudrate, force=False):
        raise self._error

    def disconnect(self, session_id):
        raise self._error

    def send_frame(self, session_id, data):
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
    monkeypatch.setattr(ecu_service, "uart_pool", _FakeUart(UartWriteError("device reset")))

    res = client_with_db.post(f"/api/v1/ecu/{command_id}/send", json={"payload": {"Value": 1}})

    assert res.status_code == 500
    assert "device reset" in res.json()["detail"]


def test_connect_failure_returns_400(client_with_db, monkeypatch):
    monkeypatch.setattr(ecu_service, "uart_pool", _FakeUart(UartConnectError("no such port")))

    res = client_with_db.post("/api/v1/ecu/connect", json={"port": "COM99", "baudrate": 115200})

    assert res.status_code == 400
    assert "no such port" in res.json()["detail"]


def test_ports_failure_returns_500_and_logs_exception(client_with_db, monkeypatch, caplog):
    monkeypatch.setattr(ecu_service, "uart_pool", _FakeUart(UartError("enumeration failed")))

    with caplog.at_level("ERROR"):
        res = client_with_db.get("/api/v1/ecu/ports")

    assert res.status_code == 500
    assert any(record.exc_info for record in caplog.records)


def test_unexpected_error_is_not_swallowed(client_with_db, monkeypatch):
    monkeypatch.setattr(ecu_service, "uart_pool", _FakeUart(RuntimeError("bug")))

    with TestClient(app, raise_server_exceptions=True) as raw_client:
        with pytest.raises(RuntimeError):
            raw_client.get("/api/v1/ecu/ports")


class _RecordingUart:
    def __init__(self):
        self.sent = []
        self.logs = []

    def send_frame(self, session_id, data):
        self.sent.append(data)

    def append_tx_log(self, session_id, raw_frame_hex, parsed_data):
        log_buffer.append(direction="TX", raw_frame_hex=raw_frame_hex, parsed_data=parsed_data)
        self.logs.append((session_id, raw_frame_hex, parsed_data))


def test_send_raw_frames_bytes_and_logs_tx_entry(client_with_db, monkeypatch):
    uart = _RecordingUart()
    monkeypatch.setattr(ecu_service, "uart_pool", uart)

    expected = build_frame(0xA1, bytes([0x01, 0x02]))
    res = client_with_db.post("/api/v1/ecu/send-raw", json={"hex": expected.hex().upper()})

    assert res.status_code == 200
    assert uart.sent == [expected]
    assert res.json()["frame_hex"] == expected.hex().upper()

    entry = log_buffer.list_entries()[-1]
    assert entry.direction == "TX"
    assert entry.parsed_data["command"] == "RAW (0xA1)"
    assert entry.parsed_data["raw_cmd_hex"] == "A10102"


@pytest.mark.parametrize("bad_hex", ["", "A", "A1 01", "ZZ", "AB" * (RAW_COMMAND_MAX_BYTES + 1)])
def test_send_raw_rejects_malformed_hex_with_422(client_with_db, monkeypatch, bad_hex):
    uart = _RecordingUart()
    monkeypatch.setattr(ecu_service, "uart_pool", uart)

    res = client_with_db.post("/api/v1/ecu/send-raw", json={"hex": bad_hex})

    assert res.status_code == 422
    assert uart.sent == []


def test_send_raw_accepts_frame_without_trailing_delimiter(client_with_db, monkeypatch):
    uart = _RecordingUart()
    monkeypatch.setattr(ecu_service, "uart_pool", uart)

    res = client_with_db.post("/api/v1/ecu/send-raw", json={"hex": "071002012C27D8"})

    assert res.status_code == 200
    assert uart.sent == [bytes.fromhex("071002012C27D800")]
    assert log_buffer.list_entries()[-1].parsed_data["raw_cmd_hex"] == "1002012C"


@pytest.mark.parametrize(
    "bad_frame",
    [
        "071002012C27D900",  # CRC16 off by one bit
        "A10102",            # bare CMD + DATA, not a frame
        "0010020100",        # zero code byte
        "08100201",          # block runs past the end
        "0410000227D800",    # zero byte hidden inside a block
    ],
)
def test_send_raw_rejects_invalid_frame_with_400(client_with_db, monkeypatch, bad_frame):
    uart = _RecordingUart()
    monkeypatch.setattr(ecu_service, "uart_pool", uart)

    res = client_with_db.post("/api/v1/ecu/send-raw", json={"hex": bad_frame})

    assert res.status_code == 400
    assert uart.sent == []


def test_send_raw_when_disconnected_returns_409(client_with_db):
    res = client_with_db.post("/api/v1/ecu/send-raw", json={"hex": build_frame(0xA1, b"").hex()})

    assert res.status_code == 409


def test_send_raw_text_appends_crlf_with_no_cobs_or_crc(client_with_db, monkeypatch):
    uart = _RecordingUart()
    monkeypatch.setattr(ecu_service, "uart_pool", uart)

    res = client_with_db.post("/api/v1/ecu/send-raw-text", json={"text": "abc"})

    assert res.status_code == 200
    assert uart.sent == [b"abc\r\n"]
    assert res.json()["frame_hex"] == b"abc\r\n".hex().upper()

    entry = log_buffer.list_entries()[-1]
    assert entry.direction == "TX"
    assert entry.raw_frame_hex == b"abc\r\n".hex().upper()
    assert entry.parsed_data["command"] == "FREE TEXT"
    assert entry.parsed_data["data"] == {"text": "abc"}
    assert entry.parsed_data["raw_cmd_hex"] == b"abc\r\n".hex().upper()


def test_send_raw_text_does_not_double_existing_crlf(client_with_db, monkeypatch):
    uart = _RecordingUart()
    monkeypatch.setattr(ecu_service, "uart_pool", uart)

    res = client_with_db.post("/api/v1/ecu/send-raw-text", json={"text": "abc\r\n"})

    assert res.status_code == 200
    assert uart.sent == [b"abc\r\n"]
    assert res.json()["frame_hex"] == b"abc\r\n".hex().upper()


def test_send_raw_text_rejects_empty_text_with_422(client_with_db, monkeypatch):
    uart = _RecordingUart()
    monkeypatch.setattr(ecu_service, "uart_pool", uart)

    res = client_with_db.post("/api/v1/ecu/send-raw-text", json={"text": ""})

    assert res.status_code == 422
    assert uart.sent == []


def test_send_raw_text_allows_max_bytes_including_crlf(client_with_db, monkeypatch):
    uart = _RecordingUart()
    monkeypatch.setattr(ecu_service, "uart_pool", uart)

    text = "a" * (RAW_COMMAND_MAX_BYTES - 2)
    res = client_with_db.post("/api/v1/ecu/send-raw-text", json={"text": text})

    assert res.status_code == 200
    assert len(uart.sent[0]) == RAW_COMMAND_MAX_BYTES
    assert uart.sent[0].endswith(b"\r\n")


def test_send_raw_text_rejects_oversized_text_including_crlf_with_422(client_with_db, monkeypatch):
    uart = _RecordingUart()
    monkeypatch.setattr(ecu_service, "uart_pool", uart)

    res = client_with_db.post(
        "/api/v1/ecu/send-raw-text", json={"text": "a" * (RAW_COMMAND_MAX_BYTES - 1)}
    )

    assert res.status_code == 422
    assert uart.sent == []


def test_send_raw_text_when_disconnected_returns_409(client_with_db):
    res = client_with_db.post("/api/v1/ecu/send-raw-text", json={"text": "abc"})

    assert res.status_code == 409


def test_lifespan_shutdown_disconnects_uart(monkeypatch):
    import app.main as main_mod

    disconnect_calls = 0

    def _fake_disconnect():
        nonlocal disconnect_calls
        disconnect_calls += 1

    monkeypatch.setattr(main_mod.uart_pool, "disconnect_all", _fake_disconnect)

    with TestClient(app):
        assert disconnect_calls == 0

    assert disconnect_calls == 1
