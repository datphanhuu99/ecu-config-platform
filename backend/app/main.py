from contextlib import asynccontextmanager
import asyncio
import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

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
from app.db.session import engine
from sqlmodel import Session
from app.ecu_traffic.dispatcher.rx_registry import rx_registry
from app.ecu_traffic.streaming.log_buffer import log_buffer
from app.ecu_traffic.streaming.ws_broadcaster import ws_broadcaster
from app.ecu_traffic.transport.uart_pool import uart_pool
from app.loggers import traffic_file_logger

setup_logging()


_REAPER_INTERVAL_S = 15.0


async def _session_reaper_loop() -> None:
    while True:
        await asyncio.sleep(_REAPER_INTERVAL_S)
        try:
            uart_pool.reap_expired()
        except Exception:
            logging.getLogger(__name__).exception("Error in UART session reaper")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        with Session(engine) as session:
            rx_registry.load_all(session)
    except Exception as e:
        logging.getLogger(__name__).warning("Failed to preload RX registry: %s", e)

    ws_broadcaster.attach_loop(asyncio.get_running_loop())
    file_logger_started = traffic_file_logger.start()
    if file_logger_started:
        log_buffer.subscribe(traffic_file_logger.on_entry)
    log_buffer.subscribe(ws_broadcaster.on_entry)
    uart_pool.configure_sinks(
        ws_entry_handler=ws_broadcaster.on_entry,
        ws_close_channel=ws_broadcaster.close_channel,
        file_entry_handler=traffic_file_logger.on_entry if file_logger_started else None,
    )
    reaper_task = asyncio.create_task(_session_reaper_loop())
    try:
        yield
    finally:
        reaper_task.cancel()
        try:
            await reaper_task
        except asyncio.CancelledError:
            pass
        try:
            uart_pool.disconnect_all()
        except Exception:
            logging.getLogger(__name__).exception("Failed to disconnect UART sessions on shutdown")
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
    allow_credentials="*" not in settings.cors_origins,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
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


@app.get("/health")
def health():
    try:
        with Session(engine) as session:
            session.exec(text("SELECT 1"))
    except Exception:
        logging.getLogger(__name__).exception("Health check failed")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy"},
        )
    return {"status": "ok"}
