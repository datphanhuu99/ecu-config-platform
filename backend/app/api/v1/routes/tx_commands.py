from fastapi import APIRouter, Depends, status
from sqlmodel import Session
from typing import List

from app.db.session import get_session
from app.services.tx_command_service import TxCommandService
from app.dtos.tx_command import (
    TxCommandRead, TxCommandReadWithPayloads, TxCommandCreateWithPayloads, TxCommandSendRequest
)
from fastapi import HTTPException
from app.ecu.connection.uart_client import uart_manager
from app.ecu.protocol.frame_builder import build_frame

router = APIRouter()


@router.get("/", response_model=List[TxCommandRead])
def get_commands(offset: int = 0, limit: int = 100, db: Session = Depends(get_session)):
    """Retrieve a list of commands."""
    return TxCommandService.get_all(db, offset=offset, limit=limit)


@router.get("/{command_id}", response_model=TxCommandReadWithPayloads)
def get_command(command_id: int, db: Session = Depends(get_session)):
    """Retrieve a specific command by ID with its full nested structure."""
    return TxCommandService.get_by_id(db, command_id)


@router.post("/", response_model=TxCommandReadWithPayloads, status_code=status.HTTP_201_CREATED)
def create_command(payload: TxCommandCreateWithPayloads, db: Session = Depends(get_session)):
    """Create a new command with nested payloads and options."""
    return TxCommandService.create(db, payload)


@router.put("/{command_id}", response_model=TxCommandReadWithPayloads)
def update_command(command_id: int, payload: TxCommandCreateWithPayloads, db: Session = Depends(get_session)):
    """Update a command and sync its nested payloads and options."""
    return TxCommandService.update(db, command_id, payload)


@router.delete("/{command_id}")
def delete_command(command_id: int, db: Session = Depends(get_session)):
    """Delete a command."""
    TxCommandService.delete(db, command_id)
    return {"success": True, "message": "Command deleted successfully"}

@router.post("/{command_id}/send")
def send_command(command_id: int, request: TxCommandSendRequest, db: Session = Depends(get_session)):
    """Assemble payload, build frame and send via UART."""
    command = TxCommandService.get_by_id(db, command_id)
    if not command:
        raise HTTPException(status_code=404, detail="Command not found")
        
    data_bytes = bytearray()

    # Sort payloads by sequence to ensure correct order
    sorted_payloads = sorted(command.payloads, key=lambda p: p.sequence)

    for payload_meta in sorted_payloads:
        # Get user input from the request, fallback to configured default if key is omitted
        payload_value = request.payload.get(payload_meta.name, payload_meta.value)

        if payload_value is None:
            raise HTTPException(status_code=400, detail=f"Missing value for payload {payload_meta.name}")

        try:
            val_int = int(str(payload_value), 0)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid value for {payload_meta.name}")

        # Pack into big-endian bytes
        try:
            val_bytes = val_int.to_bytes(payload_meta.size, byteorder='big')
            data_bytes.extend(val_bytes)
        except OverflowError:
            raise HTTPException(status_code=400, detail=f"Value {val_int} is too large for {payload_meta.name}")

    try:
        cmd_int = int(str(command.id), 0)
    except ValueError:
        raise HTTPException(status_code=400, detail="Command ID is invalid")
        
    final_frame = build_frame(cmd_int, bytes(data_bytes))
    
    try:
        uart_manager.send_frame(final_frame)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send via UART: {e}")
        
    return {"success": True, "message": "Command sent", "frame_hex": final_frame.hex().upper()}

