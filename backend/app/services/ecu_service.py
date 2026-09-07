import json
import logging
from typing import List

from fastapi import HTTPException, status
from sqlmodel import Session
from app.dtos.ecu import EcuStatusResponse, EcuPortsResponse, EcuStatusData, EcuPayloadSendRequest, EcuLogEntry
from app.ecu.connection.uart_client import uart_manager
from app.ecu.connection.comm_log import comm_log
from app.repositories import tx_command_repo
from app.ecu.protocol.frame_builder import build_frame
from app.ecu.protocol.frame_parser import parse_frame
from app.validators.ecu_command_validator import EcuCommandValidator

logger = logging.getLogger("ecu_backend")

# Bound the drain so one poll can never spin on a chatty line.
MAX_RX_FRAMES_PER_POLL = 20

UNKNOWN_COMMAND_ID = 0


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
    def send_command_to_ecu(db: Session, command_id: int, request: EcuPayloadSendRequest) -> dict:
        """Assemble payload, build frame and send via UART."""
        command = tx_command_repo.get_tx_command_by_id(db, command_id)
        if not command:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Command not found")

        data_bytes = bytearray()
        sorted_payloads = sorted(command.payloads, key=lambda p: p.sequence)

        for payload_meta in sorted_payloads:
            payload_value = request.payload.get(payload_meta.name)
            
            val_int = EcuCommandValidator.validate_send_payload(payload_meta, payload_value)

            val_bytes = val_int.to_bytes(payload_meta.size, byteorder='big')
            data_bytes.extend(val_bytes)

        cmd_id = int(str(command.id), 0)

        final_frame = build_frame(cmd_id, bytes(data_bytes))

        try:
            uart_manager.send_frame(final_frame)
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to send via UART: {e}")

        comm_log.append(
            direction="TX",
            command_id=cmd_id,
            raw_bytes=final_frame.hex().upper(),
            parsed_data=json.dumps(request.payload),
        )

        return {"success": True, "message": "Command sent", "frame_hex": final_frame.hex().upper()}

    @staticmethod
    def get_logs() -> List[EcuLogEntry]:
        """Console log tail. Picks up whatever the ECU sent since the last poll."""
        EcuService._drain_incoming_frames()
        return [EcuLogEntry(**entry) for entry in comm_log.list_entries()]

    @staticmethod
    def _drain_incoming_frames() -> None:
        for _ in range(MAX_RX_FRAMES_PER_POLL):
            try:
                frame = uart_manager.receive_frame()
            except Exception as e:
                logger.warning(f"Failed to read from UART: {e}")
                return

            if not frame:
                return

            parsed = parse_frame(frame)
            if parsed is None:
                command_id, parsed_data = UNKNOWN_COMMAND_ID, "UNPARSED"
            else:
                command_id = parsed.cmd
                parsed_data = f"DATA={parsed.data.hex().upper()} CRC={'OK' if parsed.crc_ok else 'MISMATCH'}"

            comm_log.append(
                direction="RX",
                command_id=command_id,
                raw_bytes=frame.hex().upper(),
                parsed_data=parsed_data,
            )
