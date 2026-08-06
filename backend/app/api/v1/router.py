from fastapi import APIRouter

from app.api.v1.routes import tx_commands, ecu

api_router = APIRouter()

api_router.include_router(
    tx_commands.router,
    prefix="/tx-commands",
    tags=["TX Commands Configuration"]
)

api_router.include_router(
    ecu.router,
    prefix="/ecu",
    tags=["ECU Communication"]
)
