import pytest

from app.core.exceptions import ConflictError, UartNotConnectedError
from app.ecu_traffic.streaming.log_buffer import LogBuffer
from app.ecu_traffic.transport.uart_pool import UartPool


class _FakeUartClient:
    def __init__(self, buffer: LogBuffer):
        self.buffer = buffer
        self.port = None
        self.baudrate = None
        self.connected = False
        self.sent = []
        self.disconnect_calls = 0
        self._on_disconnect = None

    def set_on_disconnect(self, callback):
        self._on_disconnect = callback

    def connect(self, port: str, baudrate: int) -> None:
        self.port = port
        self.baudrate = baudrate
        self.connected = True

    def disconnect(self) -> None:
        self.connected = False
        self.disconnect_calls += 1

    def send_frame(self, data: bytes) -> None:
        if not self.connected:
            raise UartNotConnectedError("not connected")
        self.sent.append(data)

    def get_status(self) -> dict:
        return {
            "connected": self.connected,
            "port": self.port,
            "baudrate": self.baudrate,
            "error_count": 0,
            "last_updated": "2026-01-01T00:00:00+00:00",
        }


def test_two_operators_connect_different_ports_and_isolate_logs():
    pool = UartPool(client_factory=_FakeUartClient)

    pool.connect("op-a", "COM3", 115200)
    pool.connect("op-b", "COM4", 115200)

    assert pool.get_busy_ports(exclude_session_id="op-a") == ["COM4"]
    assert pool.get_busy_ports(exclude_session_id="op-b") == ["COM3"]

    pool.send_frame("op-a", b"\x01\x00")
    pool.append_tx_log("op-a", "0100", {"command": "CMD_A"})

    pool.send_frame("op-b", b"\x02\x00")
    pool.append_tx_log("op-b", "0200", {"command": "CMD_B"})

    logs_a = pool.get_logs("op-a")
    logs_b = pool.get_logs("op-b")
    assert len(logs_a) == 1 and logs_a[0].raw_frame_hex == "0100" and logs_a[0].port == "COM3"
    assert len(logs_b) == 1 and logs_b[0].raw_frame_hex == "0200" and logs_b[0].port == "COM4"


def test_connect_busy_port_raises_conflict_unless_forced():
    closed_channels = []
    pool = UartPool(client_factory=_FakeUartClient)
    pool.configure_sinks(ws_close_channel=closed_channels.append)

    pool.connect("op-a", "COM3", 115200)

    with pytest.raises(ConflictError):
        pool.connect("op-b", "COM3", 115200, force=False)

    # Force takeover evicts op-a and grants COM3 to op-b
    pool.connect("op-b", "COM3", 115200, force=True)
    assert closed_channels == ["op-a"]
    assert pool.get_status("op-a")["connected"] is False
    assert pool.get_status("op-b")["connected"] is True
    assert pool.get_status("op-b")["port"] == "COM3"


def test_reap_expired_releases_idle_and_ws_disconnected_sessions():
    closed_channels = []
    pool = UartPool(
        client_factory=_FakeUartClient,
        idle_ttl_s=100.0,
        ws_disconnect_grace_s=30.0,
    )
    pool.configure_sinks(ws_close_channel=closed_channels.append)

    pool.connect("op-idle", "COM3", 115200)
    pool.connect("op-ws", "COM4", 115200)
    pool.on_ws_connect("op-ws")
    pool.on_ws_disconnect("op-ws")

    # After 40s: op-ws exceeds ws_disconnect_grace_s (30s), op-idle is still within 100s
    base_time = pool._sessions_by_id["op-idle"].last_activity
    reaped = pool.reap_expired(now=base_time + 40.0)
    assert reaped == ["COM4"]
    assert pool.get_status("op-ws")["connected"] is False
    assert pool.get_status("op-idle")["connected"] is True

    # After 120s: op-idle exceeds idle_ttl_s (100s)
    reaped_2 = pool.reap_expired(now=base_time + 120.0)
    assert reaped_2 == ["COM3"]
    assert pool.get_status("op-idle")["connected"] is False
    assert set(closed_channels) == {"op-ws", "op-idle"}


def test_hardware_disconnect_releases_port_lock_immediately():
    import time

    closed_channels = []
    created_clients = []

    def _factory(buf):
        c = _FakeUartClient(buf)
        created_clients.append(c)
        return c

    pool = UartPool(client_factory=_factory)
    pool.configure_sinks(ws_close_channel=closed_channels.append)
    pool.connect("op-a", "COM3", 115200)

    # Simulate USB cable unplugged triggering on_disconnect from UartReceiver
    created_clients[0]._on_disconnect()

    # Lock is released immediately so another operator can connect right away
    assert pool.get_busy_ports() == []
    assert pool.get_status("op-a")["connected"] is False

    # Teardown runs on a background thread; give it a moment to close WS & disconnect client
    time.sleep(0.1)
    assert created_clients[0].disconnect_calls == 1
    assert closed_channels == ["op-a"]
