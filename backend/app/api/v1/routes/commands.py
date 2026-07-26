
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.db.session import get_session
from app.ecu.protocol import ProtocolError, build_custom_frame
from app.ecu.serial_client import uart_client
from app.models.domain import CustomCommand
from app.repositories.command_repo import (
    create_custom_command,
    delete_custom_command,
    get_custom_command,
    get_custom_commands,
    update_custom_command,
)
from app.repositories.status_repo import create_console_log
from app.schemas.payload import CommandFormRequest, SendRequest
from app.services.command_svc import CommandService

router = APIRouter()

@router.get("/", response_model=list[CustomCommand])
def list_commands(skip: int = 0, limit: int = 100, db: Session = Depends(get_session)):
    return get_custom_commands(db, skip, limit)

@router.post("/", response_model=CustomCommand, status_code=status.HTTP_201_CREATED)
def create_command(payload: CommandFormRequest, db: Session = Depends(get_session)):
    command_create = CommandService.process_custom_command(payload)
    return create_custom_command(db, command_create)

@router.delete("/{command_id}")
def delete_command_endpoint(command_id: int, db: Session = Depends(get_session)):
    db_command = get_custom_command(db, command_id)
    if not db_command:
        raise HTTPException(status_code=404, detail="Command not found")
    delete_custom_command(db, db_command)
    return {"success": True, "message": "Command deleted successfully"}

@router.put("/{command_id}", response_model=CustomCommand)
def update_command_endpoint(command_id: int, payload: CommandFormRequest, db: Session = Depends(get_session)):
    db_command = get_custom_command(db, command_id)
    if not db_command:
        raise HTTPException(status_code=404, detail="Command not found")
    
    command_update = CommandService.process_custom_command(payload)
    return update_custom_command(db, db_command, command_update.dict())

@router.post("/{command_id}/send")
def send_command_endpoint(command_id: int, req: SendRequest, db: Session = Depends(get_session)):
    db_command = get_custom_command(db, command_id)
    if not db_command:
        raise HTTPException(status_code=404, detail="Command not found")
        
    import string
    hex_str = ""
    for k, v in db_command.payload.items():
        val = req.payload.get(k, v)
        if isinstance(val, dict):
            hex_val = val.get("value", "")
        else:
            hex_val = str(val)
        hex_str += hex_val.replace(' ', '')
        
    if not all(c in string.hexdigits for c in hex_str):
        raise HTTPException(status_code=400, detail="Invalid hex characters in payload. Only 0-9 and A-F are allowed.")
        
    if len(hex_str) % 2 != 0:
        hex_str = '0' + hex_str
        
    if hex_str:
        data_bytes = bytes.fromhex(hex_str)
    else:
        data_bytes = b""

    tx_frame = build_custom_frame(db_command.cmd, data_bytes)
    create_console_log(db, direction="TX", command_id=db_command.cmd, raw_bytes=tx_frame)

    try:
        resp_cmd, resp_payload = uart_client.send_and_receive_custom(db_command.cmd, data_bytes)
        rx_frame = build_custom_frame(resp_cmd, resp_payload)
        create_console_log(db, direction="RX", command_id=resp_cmd, raw_bytes=rx_frame)

        return {"success": True, "message": "Command sent successfully", "response_payload": resp_payload.hex()}
    except ProtocolError as e:
        raise HTTPException(status_code=503, detail=e.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
