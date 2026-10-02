import logging
from typing import List
from uuid import UUID

from sqlmodel import Session
from app.core.exceptions import (
    EcuCommunicationError,
    EcuConnectionError,
    EcuNotConnectedError,
    UartConnectError,
    UartError,
    UartNotConnectedError,
)
from app.schemas.ecu import EcuStatusResponse, EcuPortsResponse, EcuStatusData, EcuPayloadSendRequest, EcuLogEntry
from app.ecu_communication.transport.uart_client import uart_manager
from app.ecu_communication.streaming.log_buffer import log_buffer
from app.services.commands.tx_command_service import TxCommandService
from app.ecu_communication.protocol.frame_builder import build_frame
from app.validators.tx_command_validator import TxCommandValidator

logger = logging.getLogger(__name__)


class EcuService:
    @staticmethod
    def get_ports() -> EcuPortsResponse:
        try:
            ports = uart_manager.get_ports()
            return EcuPortsResponse(success=True, ports=ports)
        except UartError as e:
            logger.exception("Failed to list serial ports")
            raise EcuCommunicationError(str(e)) from e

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
        except UartConnectError as e:
            raise EcuConnectionError(f"Connection failed: {e}") from e

    @staticmethod
    def disconnect() -> dict:
        try:
            uart_manager.disconnect()
            return {"success": True, "message": "Disconnected successfully"}
        except UartError as e:
            logger.exception("Failed to disconnect UART")
            raise EcuCommunicationError(str(e)) from e

    @staticmethod
    def send_command_to_ecu(db: Session, id: UUID, request: EcuPayloadSendRequest) -> dict:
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
        except UartNotConnectedError as e:
            raise EcuNotConnectedError(str(e)) from e
        except UartError as e:
            raise EcuCommunicationError(f"Failed to send via UART: {e}") from e

        raw_cmd_bytes = bytearray()
        raw_cmd_bytes.extend(opcode.to_bytes(1, byteorder='big'))
        raw_cmd_bytes.extend(len(data_bytes).to_bytes(2, byteorder='big'))
        raw_cmd_bytes.extend(data_bytes)

        log_buffer.append(
            direction="TX",
            raw_frame_hex=final_frame.hex().upper(),
            parsed_data={
                "success": True,
                "command": f"{command.name} (0x{opcode:02X})",
                "data": request.payload,
                "message": "Command sent successfully",
                "raw_cmd_hex": raw_cmd_bytes.hex().upper(),
            },
        )

        return {"success": True, "message": "Command sent", "frame_hex": final_frame.hex().upper()}

    @staticmethod
    def get_logs() -> List[EcuLogEntry]:
        """Console log tail. Frames are appended by the RX pipeline; GET is read-only."""
        return [
            EcuLogEntry(
                id=entry.id,
                direction=entry.direction,
                raw_frame_hex=entry.raw_frame_hex,
                parsed_data=entry.parsed_data,
                timestamp=entry.timestamp,
            )
            for entry in log_buffer.list_entries()
        ]
   