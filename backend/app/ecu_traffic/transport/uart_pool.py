import logging
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional

from app.core.config import settings
from app.core.exceptions import ConflictError, UartNotConnectedError
from app.ecu_traffic.streaming.log_buffer import EntrySubscriber, LogBuffer, LogEntry
from app.ecu_traffic.transport.uart_client import UartClient

logger = logging.getLogger(__name__)


@dataclass
class PortSession:
    """State for one operator's exclusive connection to a UART port."""

    session_id: str
    port: str
    client: UartClient
    log_buffer: LogBuffer
    last_activity: float = field(default_factory=time.monotonic)
    ws_count: int = 0
    ws_disconnected_at: Optional[float] = None
    _ws_callback: Optional[EntrySubscriber] = None
    _file_callback: Optional[EntrySubscriber] = None


class UartPool:
    """
    Manages multiple concurrent UART connections, each exclusively owned by one
    operator session_id.

    Supports three port-release mechanisms:
    1. Explicit disconnect(session_id)
    2. Automatic reaping after idle_ttl_s or ws_disconnect_grace_s
    3. Force takeover via connect(..., force=True)
    """

    def __init__(
        self,
        client_factory: Callable[[LogBuffer], UartClient] = lambda buf: UartClient(buffer=buf),
        idle_ttl_s: float = settings.ecu_session_idle_ttl_s,
        ws_disconnect_grace_s: float = settings.ecu_ws_disconnect_grace_s,
    ):
        self._lock = threading.Lock()
        self._sessions_by_id: Dict[str, PortSession] = {}
        self._sessions_by_port: Dict[str, PortSession] = {}
        self._client_factory = client_factory
        self._idle_ttl_s = idle_ttl_s
        self._ws_disconnect_grace_s = ws_disconnect_grace_s
        self._ws_entry_handler: Optional[Callable[[LogEntry, str], None]] = None
        self._ws_close_channel: Optional[Callable[[str], None]] = None
        self._file_entry_handler: Optional[EntrySubscriber] = None

    def configure_sinks(
        self,
        ws_entry_handler: Optional[Callable[[LogEntry, str], None]] = None,
        ws_close_channel: Optional[Callable[[str], None]] = None,
        file_entry_handler: Optional[EntrySubscriber] = None,
    ) -> None:
        with self._lock:
            self._ws_entry_handler = ws_entry_handler
            self._ws_close_channel = ws_close_channel
            self._file_entry_handler = file_entry_handler

    def get_ports(self) -> List[str]:
        return UartClient().get_ports()

    def get_busy_ports(self, exclude_session_id: Optional[str] = None) -> List[str]:
        with self._lock:
            return sorted(
                port
                for port, sess in self._sessions_by_port.items()
                if sess.session_id != exclude_session_id
            )

    def get_status(self, session_id: str) -> dict:
        with self._lock:
            sess = self._sessions_by_id.get(session_id)
        if sess is None:
            return {
                "connected": False,
                "port": None,
                "baudrate": None,
                "error_count": 0,
                "last_updated": datetime.now(timezone.utc),
            }
        return sess.client.get_status()

    def get_logs(self, session_id: str) -> Optional[List[LogEntry]]:
        with self._lock:
            sess = self._sessions_by_id.get(session_id)
        if sess is None:
            return None
        return sess.log_buffer.list_entries()

    def connect(
        self,
        session_id: str,
        port: str,
        baudrate: int,
        force: bool = False,
    ) -> None:
        evicted: Optional[PortSession] = None
        previous_own: Optional[PortSession] = None

        with self._lock:
            existing_port_owner = self._sessions_by_port.get(port)
            if existing_port_owner is not None and existing_port_owner.session_id != session_id:
                if not force:
                    raise ConflictError(
                        f"Port {port} is already in use by another operator."
                    )
                evicted = self._detach_locked(existing_port_owner.session_id)

            own_session = self._sessions_by_id.get(session_id)
            if own_session is not None and own_session.port == port:
                own_session.last_activity = time.monotonic()
                own_session.client.connect(port, baudrate)
                return

            if own_session is not None:
                previous_own = self._detach_locked(session_id)

        if evicted is not None:
            logger.info("Force takeover on port %s: disconnecting previous owner %s", port, evicted.session_id)
            self._teardown_session(evicted, close_ws=True)
        if previous_own is not None:
            self._teardown_session(previous_own, close_ws=False)

        buf = LogBuffer()
        client = self._client_factory(buf)
        session = PortSession(
            session_id=session_id,
            port=port,
            client=client,
            log_buffer=buf,
        )
        if hasattr(client, "set_on_disconnect"):
            client.set_on_disconnect(lambda _sid=session_id, _port=port: self._on_hardware_disconnect(_sid, _port))
        self._attach_sinks(session)

        try:
            client.connect(port, baudrate)
        except Exception:
            self._detach_sinks(session)
            raise

        with self._lock:
            # Guard against a concurrent connect winning the same port while opening serial
            if port in self._sessions_by_port:
                self._detach_sinks(session)
                client.disconnect()
                raise ConflictError(f"Port {port} is already in use by another operator.")
            self._sessions_by_id[session_id] = session
            self._sessions_by_port[port] = session

    def disconnect(self, session_id: str) -> None:
        with self._lock:
            sess = self._detach_locked(session_id)
        if sess is not None:
            self._teardown_session(sess, close_ws=False)

    def _on_hardware_disconnect(self, session_id: str, port: str) -> None:
        """Release port lock immediately when the serial device drops (e.g. USB unplugged)."""
        with self._lock:
            sess = self._sessions_by_id.get(session_id)
            if sess is None or sess.port != port:
                return
            detached = self._detach_locked(session_id)
        if detached is not None:
            logger.warning("Serial link lost on port %s (session %s); releasing port.", port, session_id)
            # Teardown on a separate thread because this callback runs on UartReceiver's thread.
            threading.Thread(
                target=self._teardown_session,
                args=(detached, True),
                name=f"ecu-cleanup-{port}",
                daemon=True,
            ).start()

    def send_frame(self, session_id: str, data: bytes) -> str:
        with self._lock:
            sess = self._sessions_by_id.get(session_id)
            if sess is None:
                raise UartNotConnectedError("UART port is not connected.")
            sess.last_activity = time.monotonic()
            client = sess.client
            port = sess.port
        client.send_frame(data)
        return port

    def append_tx_log(
        self,
        session_id: str,
        raw_frame_hex: str,
        parsed_data: dict,
    ) -> None:
        with self._lock:
            sess = self._sessions_by_id.get(session_id)
        if sess is not None:
            sess.log_buffer.append(
                direction="TX",
                raw_frame_hex=raw_frame_hex,
                parsed_data=parsed_data,
                port=sess.port,
            )

    def on_ws_connect(self, session_id: str) -> None:
        with self._lock:
            sess = self._sessions_by_id.get(session_id)
            if sess is not None:
                sess.ws_count += 1
                sess.ws_disconnected_at = None
                sess.last_activity = time.monotonic()

    def on_ws_disconnect(self, session_id: str) -> None:
        with self._lock:
            sess = self._sessions_by_id.get(session_id)
            if sess is not None:
                sess.ws_count = max(0, sess.ws_count - 1)
                if sess.ws_count == 0:
                    sess.ws_disconnected_at = time.monotonic()

    def reap_expired(self, now: Optional[float] = None) -> List[str]:
        """Disconnect sessions exceeding idle TTL or WebSocket disconnect grace."""
        current = time.monotonic() if now is None else now
        expired_sessions: List[PortSession] = []

        with self._lock:
            for sid, sess in list(self._sessions_by_id.items()):
                idle_expired = (current - sess.last_activity) >= self._idle_ttl_s
                ws_expired = (
                    sess.ws_count == 0
                    and sess.ws_disconnected_at is not None
                    and (current - sess.ws_disconnected_at) >= self._ws_disconnect_grace_s
                )
                if idle_expired or ws_expired:
                    detached = self._detach_locked(sid)
                    if detached is not None:
                        expired_sessions.append(detached)

        reaped_ports: List[str] = []
        for sess in expired_sessions:
            logger.info("Reaping expired UART session %s on port %s", sess.session_id, sess.port)
            self._teardown_session(sess, close_ws=True)
            reaped_ports.append(sess.port)
        return reaped_ports

    def disconnect_all(self) -> None:
        with self._lock:
            sessions = list(self._sessions_by_id.values())
            self._sessions_by_id.clear()
            self._sessions_by_port.clear()
        for sess in sessions:
            self._teardown_session(sess, close_ws=True)

    def _detach_locked(self, session_id: str) -> Optional[PortSession]:
        sess = self._sessions_by_id.pop(session_id, None)
        if sess is not None and self._sessions_by_port.get(sess.port) is sess:
            self._sessions_by_port.pop(sess.port, None)
        return sess

    def _attach_sinks(self, session: PortSession) -> None:
        with self._lock:
            ws_handler = self._ws_entry_handler
            file_handler = self._file_entry_handler
        if file_handler is not None:
            session._file_callback = file_handler
            session.log_buffer.subscribe(file_handler)
        if ws_handler is not None:
            sid = session.session_id
            cb = lambda entry, _sid=sid, _h=ws_handler: _h(entry, _sid)
            session._ws_callback = cb
            session.log_buffer.subscribe(cb)

    def _detach_sinks(self, session: PortSession) -> None:
        if session._ws_callback is not None:
            session.log_buffer.unsubscribe(session._ws_callback)
            session._ws_callback = None
        if session._file_callback is not None:
            session.log_buffer.unsubscribe(session._file_callback)
            session._file_callback = None

    def _teardown_session(self, session: PortSession, close_ws: bool) -> None:
        try:
            session.client.disconnect()
        except Exception:
            logger.exception("Error disconnecting UART port %s", session.port)
        self._detach_sinks(session)
        if close_ws and self._ws_close_channel is not None:
            self._ws_close_channel(session.session_id)


uart_pool = UartPool()
