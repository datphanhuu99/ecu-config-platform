import json
import logging
from typing import List

from fastapi import HTTPException, status
from sqlmodel import Session
from app.schemas.ecu import EcuStatusResponse, EcuPortsResponse, EcuStatusData, EcuPayloadSendRequest, EcuLogEntry
from app.ecu.transport.uart_client import uart_manager
from app.ecu.streaming.log_buffer import log_buffer
from app.services.tx_command_service import TxCommandService
from app.ecu.protocol.frame_builder import build_frame
from app.validators.tx_command_validator import TxCommandValidator

logger = logging.getLogger(__name__)


class EcuService:
    @staticmethod
    def get_ports() -> EcuPortsResponse:
        try:
            ports = uart_manager.get_ports()
            return EcuPortsResponse(success=True, ports=ports)
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

    @staticmethod
    def get_status() -> EcuStatusResponse:
        status_dict = uart_manager.get_status()
        status_data = EcuStatusData(**status_dict)
        return EcuStatusResponse(success=True, status=status_data)

    @staticmethod
    def connect(port: str, baudrate: int) -> dict:
        try:
            uart_manager.connect(port, baudrate)
            return {"success": True, "message": "Connected successfully"}
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Connection failed: {str(e)}")

    @staticmethod
    def disconnect() -> dict:
        try:
            uart_manager.disconnect()
            return {"success": True, "message": "Disconnected successfully"}
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

    @staticmethod
    def send_command_to_ecu(db: Session, id: int, request: EcuPayloadSendRequest) -> dict:
        """Assemble payload, build frame and send via UART."""
        command = TxCommandService.get_by_id(db, id)

        data_bytes = bytearray()
        sorted_payloads = sorted(command.payloads, key=lambda p: p.sequence)

        for payload_meta in sorted_payloads:
            payload_value = request.payload.get(payload_meta.name)

            val_int = TxCommandValidator.validate_send_payload(payload_meta, payload_value)

            val_bytes = val_int.to_bytes(payload_meta.size, byteorder='big')
            data_bytes.extend(val_bytes)

        opcode = command.opcode

        final_frame = build_frame(opcode, bytes(data_bytes))

        try:
            uart_manager.send_frame(final_frame)
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to send via UART: {e}")

        log_buffer.append(
            direction="TX",
            opcode=opcode,
            raw_bytes=final_frame.hex().upper(),
            parsed_data=json.dumps(request.payload),
        )

        return {"success": True, "message": "Command sent", "frame_hex": final_frame.hex().upper()}

    @staticmethod
    def get_logs() -> List[EcuLogEntry]:
        """Console log tail. Frames are appended by the RX pipeline; GET is read-only."""
        return [
            EcuLogEntry(
                id=entry.id,
                direction=entry.direction,
                opcode=entry.opcode,
                raw_bytes=entry.raw_bytes,
                parsed_data=entry.parsed_data,
                timestamp=entry.timestamp,
            )
            for entry in log_buffer.list_entries()
        ]
   