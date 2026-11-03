from fastapi import APIRouter

from app.api.v1.routes import tx_commands, rx_commands, ecu_control, log_stream, commands_sync, tags

api_router = APIRouter()

api_router.include_router(
    tx_commands.router,
    prefix="/tx-commands",
    tags=["TX Commands Configuration"]
)

api_router.include_router(
    rx_commands.router,
    prefix="/rx-commands",
    tags=["RX Commands Configuration"]
)

api_router.include_router(
    ecu_control.router,
    prefix="/ecu",
    tags=["ECU Communication"]
)

api_router.include_router(
    log_stream.router,
    prefix="/ecu/ws",
    tags=["ECU Realtime Log"]
)

api_router.include_router(
    commands_sync.router,
    prefix="/sync",
    tags=["Commands Sync"]
)

api_router.include_router(
    tags.router,
    prefix="/tags",
    tags=["Tags"]
)
