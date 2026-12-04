from typing import List
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Request, Response
from sqlmodel import Session

from app.core.config import settings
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


def get_ecu_session_id(request: Request, response: Response) -> str:
    """Identify the operator via an HttpOnly cookie so URLs stay unchanged."""
    cookie_name = settings.ecu_session_cookie_name
    session_id = request.cookies.get(cookie_name)
    if not session_id:
        session_id = str(uuid4())
        response.set_cookie(
            key=cookie_name,
            value=session_id,
            httponly=True,
            samesite="lax",
        )
    return session_id


@router.get("/ports", response_model=EcuPortsResponse)
def get_ports(session_id: str = Depends(get_ecu_session_id)):
    return EcuService.get_ports(session_id=session_id)


@router.get("/logs", response_model=List[EcuLogEntry])
def get_logs(session_id: str = Depends(get_ecu_session_id)):
    return EcuService.get_logs(session_id=session_id)


@router.get("/status", response_model=EcuStatusResponse)
def get_status(session_id: str = Depends(get_ecu_session_id)):
    return EcuService.get_status(session_id=session_id)


@router.post("/connect", response_model=ActionResponse)
def connect(req: EcuConnectRequest, session_id: str = Depends(get_ecu_session_id)):
    return EcuService.connect(session_id, req.port, req.baudrate, force=req.force)


@router.post("/disconnect", response_model=ActionResponse)
def disconnect(session_id: str = Depends(get_ecu_session_id)):
    return EcuService.disconnect(session_id=session_id)


@router.post("/send-raw", response_model=EcuSendResponse)
def send_raw(request: EcuRawSendRequest, session_id: str = Depends(get_ecu_session_id)):
    """Validate a user-typed wire frame (COBS + CRC16) and send it via UART."""
    return EcuService.send_raw_to_ecu(request, session_id=session_id)


@router.post("/send-raw-text", response_model=EcuSendResponse)
def send_raw_text(request: EcuRawTextSendRequest, session_id: str = Depends(get_ecu_session_id)):
    """Send free-style console text terminated with CRLF, with no COBS/CRC framing."""
    return EcuService.send_free_text_to_ecu(request, session_id=session_id)


@router.post("/{id}/send", response_model=EcuSendResponse)
def send_command(
    id: UUID,
    request: EcuPayloadSendRequest,
    db: Session = Depends(get_session),
    session_id: str = Depends(get_ecu_session_id),
):
    """Assemble payload, build frame and send via UART."""
    return EcuService.send_command_to_ecu(db, id, request, session_id=session_id)
