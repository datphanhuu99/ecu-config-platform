import json

import pytest
from fastapi.testclient import TestClient

from app.ecu.streaming.log_buffer import log_buffer
from app.ecu.streaming.ws_broadcaster import ws_broadcaster
from app.main import app


@pytest.fixture(autouse=True)
def clean_state():
    log_buffer.clear()
    yield
    log_buffer.clear()


def test_ws_endpoint_sends_snapshot_on_connect():
    log_buffer.append(direction="TX", opcode=0x01, raw_bytes="AA", parsed_data="prev")

    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/ecu/ws/logs") as ws:
            first = json.loads(ws.receive_text())

    assert first["type"] == "snapshot"
    assert len(first["entries"]) == 1
    assert first["entries"][0]["direction"] == "TX"
    assert first["entries"][0]["opcode"] == 0x01
    assert first["entries"][0]["timestamp"].endswith("+00:00")


def test_ws_endpoint_streams_new_entry_after_connect():
    with TestClient(app) as client:
        with client.websocket_connect("/api/v1/ecu/ws/logs") as ws:
            ws.receive_text()  # discard snapshot
            log_buffer.append(direction="RX", opcode=0x2A, raw_bytes="BEEF", parsed_data="hello")
            msg = json.loads(ws.receive_text())

    assert msg["type"] == "entry"
    assert msg["entry"]["direction"] == "RX"
    assert msg["entry"]["opcode"] == 0x2A
    assert msg["entry"]["raw_bytes"] == "BEEF"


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

            log_buffer.append(direction="TX", opcode=0x99, raw_bytes="CC", parsed_data=None)
            msg_a = json.loads(ws_a.receive_text())
            msg_b = json.loads(ws_b.receive_text())

    # Ids keep counting across tests (clear() empties the ring, not the counter),
    # so assert both clients saw the same entry rather than a fixed id.
    assert msg_a["entry"]["id"] == msg_b["entry"]["id"]
    assert msg_a["entry"]["opcode"] == 0x99
