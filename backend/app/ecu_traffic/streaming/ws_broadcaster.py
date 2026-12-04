import asyncio
import dataclasses
import json
import logging
import threading
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional, Protocol

from app.core.config import settings
from app.ecu_traffic.streaming.log_buffer import LogEntry

logger = logging.getLogger(__name__)

class WsClientLike(Protocol):
    async def send_text(self, data: str) -> None: ...
    async def close(self) -> None: ...


@dataclass
class _ClientState:
    ws: WsClientLike
    channel: str = "default"
    sent: int = 0
    dropped: int = 0


class WsBroadcaster:
    """
    Fan-out LogEntry events from any thread to all connected websockets.

    Bridge from a sync thread (RxDispatcher) into the asyncio loop with
    run_coroutine_threadsafe. A slow client is unsubscribed silently after
    SEND_TIMEOUT_S so the dispatcher never blocks on the network.
    """

    def __init__(self, send_timeout_s: float = settings.ws_send_timeout_s):
        self._clients: dict[int, _ClientState] = {}
        self._lock = threading.Lock()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._send_timeout_s = send_timeout_s

    def attach_loop(self, loop: Optional[asyncio.AbstractEventLoop]) -> None:
        """Called from lifespan startup/shutdown so on_entry knows where to schedule."""
        self._loop = loop

    def subscribe(self, ws: WsClientLike, channel: str = "default") -> None:
        with self._lock:
            self._clients[id(ws)] = _ClientState(ws=ws, channel=channel)
        logger.info("WS client %d subscribed to channel=%s (total=%d)", id(ws), channel, self.client_count)

    def unsubscribe(self, ws: WsClientLike) -> None:
        with self._lock:
            state = self._clients.pop(id(ws), None)
        if state is not None:
            logger.info(
                "WS client %d disconnected (sent=%d, dropped=%d, remaining=%d)",
                id(ws), state.sent, state.dropped, self.client_count,
            )

    @property
    def client_count(self) -> int:
        with self._lock:
            return len(self._clients)

    def on_entry(self, entry: LogEntry, channel: str = "default") -> None:
        """Log buffer subscriber; runs on the thread that called append."""
        loop = self._loop
        if loop is None or loop.is_closed():
            return
        with self._lock:
            targets = [s for s in self._clients.values() if s.channel == channel]
        if not targets:
            return

        payload = json.dumps({"type": "entry", "entry": entry_to_dict(entry)})
        for state in targets:
            asyncio.run_coroutine_threadsafe(self._send_one(state, payload), loop)

    def close_channel(self, channel: str) -> None:
        """Close and unsubscribe all WS clients attached to a channel (e.g. on force takeover)."""
        loop = self._loop
        with self._lock:
            targets = [s for s in self._clients.values() if s.channel == channel]
            for s in targets:
                self._clients.pop(id(s.ws), None)
        if loop is None or loop.is_closed():
            return
        for state in targets:
            asyncio.run_coroutine_threadsafe(self._close_only(state.ws), loop)

    async def _close_only(self, ws: WsClientLike) -> None:
        try:
            await ws.close()
        except Exception:
            logger.debug("WS client %d already gone while closing channel", id(ws))

    async def _send_one(self, state: _ClientState, payload: str) -> None:
        try:
            await asyncio.wait_for(state.ws.send_text(payload), timeout=self._send_timeout_s)
            state.sent += 1
        except asyncio.TimeoutError:
            await self._drop(state)
        except Exception:
            logger.exception("Unexpected error broadcasting to WS client %d", id(state.ws))
            await self._drop(state)

    async def _drop(self, state: _ClientState) -> None:
        """Stop feeding a client and hang up on it."""
        state.dropped += 1
        self.unsubscribe(state.ws)
        # The route is parked in receive_text(), so dropping the subscription
        # alone leaves the peer holding a socket that will never carry another
        # entry and never fires onclose. Close it so the client reconnects.
        try:
            await state.ws.close()
        except Exception:
            logger.debug("WS client %d already gone while closing", id(state.ws))


def entry_to_dict(entry: LogEntry) -> dict[str, Any]:
    data = dataclasses.asdict(entry)
    ts = data["timestamp"]
    if isinstance(ts, datetime):
        data["timestamp"] = ts.isoformat()
    if isinstance(data.get("id"), uuid.UUID):
        data["id"] = str(data["id"])
    return data


def snapshot_payload(entries: list[LogEntry]) -> str:
    return json.dumps({"type": "snapshot", "entries": [entry_to_dict(e) for e in entries]})


ws_broadcaster = WsBroadcaster()
