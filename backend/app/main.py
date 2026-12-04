from contextlib import asynccontextmanager
import asyncio
import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import (
    ConflictError,
    DomainError,
    DomainValidationError,
    EcuCommunicationError,
    EcuConnectionError,
    InvalidConfigurationError,
    NotFoundError,
)
from app.core.logging import setup_logging
from app.db.session import init_db, engine
from sqlmodel import Session
from app.ecu_traffic.dispatcher.rx_registry import rx_registry
from app.ecu_traffic.streaming.log_buffer import log_buffer
from app.ecu_traffic.streaming.ws_broadcaster import ws_broadcaster
from app.ecu_traffic.transport.uart_client import uart_manager
from app.loggers import traffic_file_logger

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    try:
        with Session(engine) as session:
            rx_registry.load_all(session)
    except Exception as e:
        logging.getLogger(__name__).warning("Failed to preload RX registry: %s", e)

    ws_broadcaster.attach_loop(asyncio.get_running_loop())
    if traffic_file_logger.start():
        log_buffer.subscribe(traffic_file_logger.on_entry)
    log_buffer.subscribe(ws_broadcaster.on_entry)
    try:
        yield
    finally:
        try:
            uart_manager.disconnect()
        except Exception:
            logging.getLogger(__name__).exception("Failed to disconnect UART on shutdown")
        log_buffer.unsubscribe(ws_broadcaster.on_entry)
        log_buffer.unsubscribe(traffic_file_logger.on_entry)
        traffic_file_logger.stop()
        ws_broadcaster.attach_loop(None)

app = FastAPI(
    title="ECU Configurator API",
    description="API for ECU Configurator via UART",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Checked in order, so subclasses must precede their base classes.
_DOMAIN_ERROR_STATUS = (
    (NotFoundError, status.HTTP_404_NOT_FOUND),
    (ConflictError, status.HTTP_409_CONFLICT),
    (DomainValidationError, status.HTTP_400_BAD_REQUEST),
    (EcuConnectionError, status.HTTP_400_BAD_REQUEST),
    (InvalidConfigurationError, status.HTTP_500_INTERNAL_SERVER_ERROR),
    (EcuCommunicationError, status.HTTP_500_INTERNAL_SERVER_ERROR),
)


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
    status_code = next(
        (code for cls, code in _DOMAIN_ERROR_STATUS if isinstance(exc, cls)),
        status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
    return JSONResponse(status_code=status_code, content={"detail": exc.message})


# Register all API Routes to the application
app.include_router(api_router, prefix="/api/v1")

@app.get("/")
def root():
    return {"message": "Welcome to ECU Configurator API."}
