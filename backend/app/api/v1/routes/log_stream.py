import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.config import settings
from app.ecu_traffic.streaming.log_buffer import log_buffer
from app.ecu_traffic.streaming.ws_broadcaster import snapshot_payload, ws_broadcaster
from app.ecu_traffic.transport.uart_pool import uart_pool

logger = logging.getLogger(__name__)

router = APIRouter()

# RFC 6455 reserves 4000-4999 for application-defined close codes.
WS_POLICY_VIOLATION_CODE = 4403


def _origin_allowed(origin: str | None) -> bool:
    """Non-browser clients send no Origin; auth will gate them in a later commit."""
    if origin is None:
        return True
    allowed = settings.cors_origins
    return "*" in allowed or origin in allowed


@router.websocket("/logs")
async def stream_logs(ws: WebSocket) -> None:
    # CORS middleware does not apply to WebSocket; enforce the same whitelist here.
    origin = ws.headers.get("origin")
    if not _origin_allowed(origin):
        logger.warning("WS reject: origin %s not in whitelist", origin)
        await ws.close(code=WS_POLICY_VIOLATION_CODE)
        return

    session_id = ws.cookies.get(settings.ecu_session_cookie_name)
    channel = session_id if session_id else "default"

    await ws.accept()
    if session_id:
        uart_pool.on_ws_connect(session_id)
    # Subscribe before snapshot so any append during the snapshot send still
    # reaches this client; the client dedupes by entry.id.
    ws_broadcaster.subscribe(ws, channel=channel)
    try:
        entries = uart_pool.get_logs(session_id) if session_id else None
        if entries is None:
            entries = log_buffer.list_entries()
        await ws.send_text(snapshot_payload(entries))
    except Exception:
        logger.exception("Failed to send snapshot to WS client %d", id(ws))
        ws_broadcaster.unsubscribe(ws)
        if session_id:
            uart_pool.on_ws_disconnect(session_id)
        await ws.close()
        return

    try:
        # Blocks until the client goes away; incoming frames are ignored today.
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    except Exception:
        logger.exception("Unexpected error on WS client %d", id(ws))
    finally:
        ws_broadcaster.unsubscribe(ws)
        if session_id:
            uart_pool.on_ws_disconnect(session_id)
