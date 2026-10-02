import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.config import get_settings
from app.ecu_communication.streaming.log_buffer import log_buffer
from app.ecu_communication.streaming.ws_broadcaster import snapshot_payload, ws_broadcaster

logger = logging.getLogger(__name__)

router = APIRouter()

# RFC 6455 reserves 4000-4999 for application-defined close codes.
WS_POLICY_VIOLATION_CODE = 4403


def _origin_allowed(origin: str | None) -> bool:
    """Non-browser clients send no Origin; auth will gate them in a later commit."""
    if origin is None:
        return True
    allowed = get_settings().cors_origins
    return "*" in allowed or origin in allowed


@router.websocket("/logs")
async def stream_logs(ws: WebSocket) -> None:
    # CORS middleware does not apply to WebSocket; enforce the same whitelist here.
    origin = ws.headers.get("origin")
    if not _origin_allowed(origin):
        logger.warning("WS reject: origin %s not in whitelist", origin)
        await ws.close(code=WS_POLICY_VIOLATION_CODE)
        return

    await ws.accept()
    # Subscribe before snapshot so any append during the snapshot send still
    # reaches this client; the client dedupes by entry.id.
    ws_broadcaster.subscribe(ws)
    try:
        await ws.send_text(snapshot_payload(log_buffer.list_entries()))
    except Exception:
        logger.exception("Failed to send snapshot to WS client %d", id(ws))
        ws_broadcaster.unsubscribe(ws)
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
