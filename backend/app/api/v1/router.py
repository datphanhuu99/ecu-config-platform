from fastapi import APIRouter

from app.api.v1.routes import commands, status

api_router = APIRouter()

api_router.include_router(
    status.router,
    prefix="/ecu",
    tags=["ECU Status & Connection"]
)

api_router.include_router(
    commands.router,
    prefix="/commands",
    tags=["Custom Commands"]
)
