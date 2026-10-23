import asyncio
import json
import logging
import threading
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from app.ecu_communication.streaming.log_buffer import LogBuffer, LogEntry
from app.ecu_communication.streaming.ws_broadcaster import WsBroadcaster, entry_to_dict


def _make_entry(entry_id: int = 1) -> LogEntry:
    return LogEntry(
        id=entry_id,
        direction="RX",
        raw_frame_hex="AABB",
        parsed_data={
            "success": True,
            "command": "Test (0x42)",
            "data": {"val": 1},
            "message": None,
            "raw_cmd_hex": "420101",
        },
        timestamp=datetime(2026, 9, 12, 10, 0, 0, tzinfo=timezone.utc),
    )


def _run_broadcaster_from_worker(broadcaster: WsBroadcaster, entry: LogEntry) -> None:
    """Call on_entry from a real worker thread to exercise the run_coroutine_threadsafe path."""
    t = threading.Thread(target=broadcaster.on_entry, args=(entry,))
    t.start()
    t.join(timeout=2)


def test_entry_to_dict_serialises_datetime_as_isoformat():
    payload = entry_to_dict(_make_entry())
    assert payload["timestamp"] == "2026-09-12T10:00:00+00:00"
    # Round-trip through json to guarantee it is JSON-safe.
    assert json.loads(json.dumps(payload))["direction"] == "RX"


def test_log_buffer_subscriber_exception_logs_uuid_and_continues(caplog):
    buf = LogBuffer(max_entries=10)
    received = []

    def bad_subscriber(_entry: LogEntry) -> None:
        raise RuntimeError("subscriber boom")

    def good_subscriber(entry: LogEntry) -> None:
        received.append(entry.id)

    buf.subscribe(bad_subscriber)
    buf.subscribe(good_subscriber)

    with caplog.at_level(logging.ERROR):
        entry = buf.append(direction="TX", raw_frame_hex="010200")

    assert received == [entry.id]
    assert f"entry id={entry.id}" in caplog.text


def test_broadcaster_reports_zero_clients_before_subscribe():
    broadcaster = WsBroadcaster()
    assert broadcaster.client_count == 0


def test_subscribe_and_unsubscribe_track_client_count():
    broadcaster = WsBroadcaster()
    ws_a = AsyncMock()
    ws_b = AsyncMock()

    broadcaster.subscribe(ws_a)
    broadcaster.subscribe(ws_b)
    assert broadcaster.client_count == 2

    broadcaster.unsubscribe(ws_a)
    assert broadcaster.client_count == 1
    broadcaster.unsubscribe(ws_b)
    assert broadcaster.client_count == 0


def test_unsubscribe_unknown_client_is_noop():
    broadcaster = WsBroadcaster()
    broadcaster.unsubscribe(AsyncMock())


@pytest.mark.asyncio
async def test_on_entry_sends_json_to_all_clients():
    broadcaster = WsBroadcaster()
    broadcaster.attach_loop(asyncio.get_running_loop())

    ws_a, ws_b = AsyncMock(), AsyncMock()
    broadcaster.subscribe(ws_a)
    broadcaster.subscribe(ws_b)

    _run_broadcaster_from_worker(broadcaster, _make_entry(7))
    # Give the loop a chance to drain scheduled coroutines.
    await asyncio.sleep(0.1)

    for ws in (ws_a, ws_b):
        assert ws.send_text.await_count == 1
        payload = json.loads(ws.send_text.await_args.args[0])
        assert payload["type"] == "entry"
        assert payload["entry"]["id"] == 7


@pytest.mark.asyncio
async def test_on_entry_without_loop_is_noop():
    broadcaster = WsBroadcaster()  # no attach_loop
    ws = AsyncMock()
    broadcaster.subscribe(ws)
    broadcaster.on_entry(_make_entry())
    await asyncio.sleep(0.05)
    ws.send_text.assert_not_awaited()


@pytest.mark.asyncio
async def test_on_entry_without_subscribers_does_not_raise():
    broadcaster = WsBroadcaster()
    broadcaster.attach_loop(asyncio.get_running_loop())
    _run_broadcaster_from_worker(broadcaster, _make_entry())
    await asyncio.sleep(0.05)


@pytest.mark.asyncio
async def test_client_that_raises_is_dropped():
    broadcaster = WsBroadcaster()
    broadcaster.attach_loop(asyncio.get_running_loop())

    good = AsyncMock()
    bad = AsyncMock()
    # The broadcaster calls ws.send_text(), so the failure has to sit on that
    # child mock — a side_effect on the parent is never reached.
    bad.send_text.side_effect = RuntimeError("client gone")
    broadcaster.subscribe(good)
    broadcaster.subscribe(bad)

    _run_broadcaster_from_worker(broadcaster, _make_entry())
    await asyncio.sleep(0.1)

    assert broadcaster.client_count == 1
    good.send_text.assert_awaited_once()


@pytest.mark.asyncio
async def test_slow_client_times_out_and_is_dropped():
    broadcaster = WsBroadcaster()
    broadcaster.attach_loop(asyncio.get_running_loop())

    async def sleeper(_: str) -> None:
        await asyncio.sleep(5)

    slow = AsyncMock()
    slow.send_text.side_effect = sleeper
    broadcaster.subscribe(slow)

    # Patch the module-level timeout so the test does not have to wait a real second.
    import app.ecu_communication.streaming.ws_broadcaster as ws_mod
    original_timeout = ws_mod.SEND_TIMEOUT_S
    ws_mod.SEND_TIMEOUT_S = 0.05
    try:
        _run_broadcaster_from_worker(broadcaster, _make_entry())
        await asyncio.sleep(0.2)
    finally:
        ws_mod.SEND_TIMEOUT_S = original_timeout

    assert broadcaster.client_count == 0
