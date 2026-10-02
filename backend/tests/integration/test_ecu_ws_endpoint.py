import json

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.ecu_communication.streaming.log_buffer import log_buffer
from app.ecu_communication.streaming.ws_broadcaster import ws_broadcaster
from app.main import app


@pytest.fixture(autouse=True)
def clean_state():
    log_buffer.clear()
    yield
    log_buffer.clear()


def test_ws_endpoint_sends_snapshot_on_connect():
    log_buffer.append(direction="TX", raw_frame_hex="AA", parsed_data={"success": True, "command": "Test (0x01)", "data": None, "message": "prev", "raw_cmd_hex": "AA"})

    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/ecu/ws/logs") as ws:
            first = json.loads(ws.receive_text())

    assert first["type"] == "snapshot"
    assert len(first["entries"]) == 1
    assert first["entries"][0]["direction"] == "TX"
    assert first["entries"][0]["raw_frame_hex"] == "AA"
    assert first["entries"][0]["timestamp"].endswith("+00:00")


def test_ws_endpoint_streams_new_entry_after_connect():
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/ecu/ws/logs") as ws:
            ws.receive_text()  # discard snapshot
            log_buffer.append(
                direction="RX",
                raw_frame_hex="BEEF",
                parsed_data={"success": True, "command": "Test (0x2A)", "data": {"status": 1}, "message": None, "raw_cmd_hex": "BEEF"},
            )
            msg = json.loads(ws.receive_text())

    assert msg["type"] == "entry"
    assert msg["entry"]["direction"] == "RX"
    assert msg["entry"]["raw_frame_hex"] == "BEEF"


def test_ws_endpoint_unsubscribes_on_client_disconnect():
    with TestClient(app) as client:
        assert ws_broadcaster.client_count == 0
        with client.websocket_connect("/api/v1/ecu/ws/logs") as ws:
            ws.receive_text()
            assert ws_broadcaster.client_count == 1
        # Give the server a moment to run the finally block.
        import time
        for _ in range(20):
            if ws_broadcaster.client_count == 0:
                break
            time.sleep(0.05)
        assert ws_broadcaster.client_count == 0


def test_ws_endpoint_fans_out_to_multiple_clients():
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/ecu/ws/logs") as ws_a, \
             client.websocket_connect("/api/v1/ecu/ws/logs") as ws_b:
            ws_a.receive_text()
            ws_b.receive_text()

            log_buffer.append(direction="TX", raw_frame_hex="CC", parsed_data=None)
            msg_a = json.loads(ws_a.receive_text())
            msg_b = json.loads(ws_b.receive_text())

    # Ids keep counting across tests (clear() empties the ring, not the counter),
    # so assert both clients saw the same entry rather than a fixed id.
    assert msg_a["entry"]["id"] == msg_b["entry"]["id"]
    assert msg_a["entry"]["raw_frame_hex"] == "CC"


def test_get_logs_rest_returns_dict_parsed_data():
    log_buffer.append(
        direction="RX",
        raw_frame_hex="021008040BB85505A71D00",
        parsed_data={
            "success": True,
            "command": "Engine Telemetry (0x10)",
            "data": {"RPM": 3000, "Temperature": 85},
            "message": None,
            "raw_cmd_hex": "1000040BB85505",
        },
    )
    log_buffer.append(
        direction="RX",
        raw_frame_hex="029901AABBCC00",
        parsed_data={
            "success": False,
            "command": "Unknown (0x99)",
            "data": None,
            "message": "Command opcode 0x99 is not defined.",
            "raw_cmd_hex": "9901AABB",
        },
    )

    with TestClient(app) as client:
        res = client.get("/api/v1/ecu/logs")
        assert res.status_code == 200
        data = res.json()
        assert len(data) == 2
        assert data[0]["raw_frame_hex"] == "021008040BB85505A71D00"
        assert data[0]["parsed_data"]["success"] is True
        assert data[0]["parsed_data"]["command"] == "Engine Telemetry (0x10)"
        assert data[0]["parsed_data"]["data"]["RPM"] == 3000
        assert data[1]["raw_frame_hex"] == "029901AABBCC00"
        assert data[1]["parsed_data"]["success"] is False
        assert data[1]["parsed_data"]["command"] == "Unknown (0x99)"


def test_ws_endpoint_streams_dict_parsed_data():
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/ecu/ws/logs") as ws:
            ws.receive_text()  # discard snapshot
            log_buffer.append(
                direction="RX",
                raw_frame_hex="021A070303E801D92000",
                parsed_data={
                    "success": True,
                    "command": "MotorTelemetry (0x1A)",
                    "data": {"Speed": 1000, "Mode": 1},
                    "message": None,
                    "raw_cmd_hex": "1A000303E801",
                },
            )
            msg = json.loads(ws.receive_text())

    assert msg["type"] == "entry"
    assert msg["entry"]["raw_frame_hex"] == "021A070303E801D92000"
    assert isinstance(msg["entry"]["parsed_data"], dict)
    assert msg["entry"]["parsed_data"]["command"] == "MotorTelemetry (0x1A)"
    assert msg["entry"]["parsed_data"]["data"]["Speed"] == 1000


def test_ws_rejects_disallowed_origin():
    with TestClient(app) as client:
        with pytest.raises(WebSocketDisconnect) as exc_info:
            with client.websocket_connect(
                "/api/v1/ecu/ws/logs",
                headers={"origin": "http://evil.example"},
            ) as ws:
                ws.receive_text()
    assert exc_info.value.code == 4403


def test_ws_accepts_whitelisted_origin():
    with TestClient(app) as client:
        with client.websocket_connect(
            "/api/v1/ecu/ws/logs",
            headers={"origin": "http://localhost:5173"},
        ) as ws:
            msg = json.loads(ws.receive_text())
    assert msg["type"] == "snapshot"
