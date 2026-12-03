from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlmodel import Session
from app.db.session import get_session
from app.schemas.common import ActionResponse
from app.schemas.ecu import (
    EcuConnectRequest,
    EcuStatusResponse,
    EcuPortsResponse,
    EcuPayloadSendRequest,
    EcuRawSendRequest,
    EcuRawTextSendRequest,
    EcuLogEntry,
    EcuSendResponse,
)
from app.services.ecu.ecu_service import EcuService

router = APIRouter()

@router.get("/ports", response_model=EcuPortsResponse)
def get_ports():
    return EcuService.get_ports()

@router.get("/logs", response_model=List[EcuLogEntry])
def get_logs():
    return EcuService.get_logs()

@router.get("/status", response_model=EcuStatusResponse)
def get_status():
    return EcuService.get_status()

@router.post("/connect", response_model=ActionResponse)
def connect(req: EcuConnectRequest):
    return EcuService.connect(req.port, req.baudrate)

@router.post("/disconnect", response_model=ActionResponse)
def disconnect():
    return EcuService.disconnect()

@router.post("/send-raw", response_model=EcuSendResponse)
def send_raw(request: EcuRawSendRequest):
    """Validate a user-typed wire frame (COBS + CRC16) and send it via UART."""
    return EcuService.send_raw_to_ecu(request)

@router.post("/send-raw-text", response_model=EcuSendResponse)
def send_raw_text(request: EcuRawTextSendRequest):
    """Send free-style console text terminated with CRLF, with no COBS/CRC framing."""
    return EcuService.send_free_text_to_ecu(request)

@router.post("/{id}/send", response_model=EcuSendResponse)
def send_command(id: UUID, request: EcuPayloadSendRequest, db: Session = Depends(get_session)):
    """Assemble payload, build frame and send via UART."""
    return EcuService.send_command_to_ecu(db, id, request)
