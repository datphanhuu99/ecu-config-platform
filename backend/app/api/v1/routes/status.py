from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from app.db.session import get_session
from app.ecu.serial_client import list_available_ports, uart_client
from app.repositories.status_repo import (
    get_console_logs,
    get_ecu_status,
    update_ecu_status,
)

router = APIRouter()

class ConnectRequest(BaseModel):
    port: str
    baudrate: int

@router.get("/ports")
def get_ports():
    return {"success": True, "ports": list_available_ports()}

@router.get("/status")
def get_status(db: Session = Depends(get_session)):
    status_obj = get_ecu_status(db)
    return {"success": True, "status": status_obj}

@router.post("/connect")
def connect_ecu(req: ConnectRequest, db: Session = Depends(get_session)):
    try:
        uart_client.connect(req.port, req.baudrate)
        update_ecu_status(db, connected=True, port=req.port, baudrate=req.baudrate)
        return {"success": True, "message": "Connected"}
    except Exception as e:
        update_ecu_status(db, connected=False, increment_error=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/disconnect")
def disconnect_ecu(db: Session = Depends(get_session)):
    try:
        uart_client.disconnect()
        update_ecu_status(db, connected=False)
        return {"success": True, "message": "Disconnected"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/logs")
def list_logs(limit: int = 100, db: Session = Depends(get_session)):
    return get_console_logs(db, limit)

class SimulatorSettings(BaseModel):
    timeout_simulation: bool
    nack_simulation: bool
    checksum_error_simulation: bool

@router.post("/mock-settings")
def update_mock_settings(settings: SimulatorSettings):
    uart_client.mock_timeout_simulation = settings.timeout_simulation
    uart_client.mock_nack_simulation = settings.nack_simulation
    uart_client.mock_checksum_error_simulation = settings.checksum_error_simulation
    return {"success": True}
