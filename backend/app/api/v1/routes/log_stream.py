import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.ecu.streaming.log_buffer import log_buffer
from app.ecu.streaming.ws_broadcaster import snapshot_payload, ws_broadcaster

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/logs")
async def stream_logs(ws: WebSocket) -> None:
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
