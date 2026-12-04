import logging
from typing import List, Optional
from uuid import UUID

from sqlmodel import Session
from app.core.exceptions import (
    DomainValidationError,
    EcuCommunicationError,
    EcuConnectionError,
    EcuNotConnectedError,
    UartConnectError,
    UartError,
    UartNotConnectedError,
)
from app.schemas.ecu import (
    EcuStatusResponse,
    EcuPortsResponse,
    EcuStatusData,
    EcuPayloadSendRequest,
    EcuRawSendRequest,
    EcuRawTextSendRequest,
    EcuLogEntry,
)
from app.ecu_traffic.streaming.log_buffer import log_buffer
from app.ecu_traffic.transport.uart_pool import uart_pool
from app.services.commands.tx_command_service import TxCommandService
from app.ecu_traffic.codec.frame_builder import build_frame
from app.ecu_traffic.codec.frame_parser import parse_frame
from app.ecu_traffic.codec.free_text import encode_free_text
from app.ecu_traffic.codec.checksum import calc_crc16_ccitt_false
from app.validators import TxCmdValidator

logger = logging.getLogger(__name__)


class EcuService:
    @staticmethod
    def get_ports(session_id: Optional[str] = None) -> EcuPortsResponse:
        try:
            ports = uart_pool.get_ports()
            busy_ports = uart_pool.get_busy_ports(exclude_session_id=session_id)
            return EcuPortsResponse(success=True, ports=ports, busy_ports=busy_ports)
        except UartError as e:
            logger.exception("Failed to list serial ports")
            raise EcuCommunicationError(str(e)) from e

    @staticmethod
    def get_status(session_id: str) -> EcuStatusResponse:
        status_dict = uart_pool.get_status(session_id)
        status_data = EcuStatusData(**status_dict)
        return EcuStatusResponse(success=True, status=status_data)

    @staticmethod
    def connect(session_id: str, port: str, baudrate: int, force: bool = False) -> dict:
        try:
            uart_pool.connect(session_id, port, baudrate, force=force)
            return {"success": True, "message": "Connected successfully"}
        except UartConnectError as e:
            raise EcuConnectionError(f"Connection failed: {e}") from e

    @staticmethod
    def disconnect(session_id: str) -> dict:
        try:
            uart_pool.disconnect(session_id)
            return {"success": True, "message": "Disconnected successfully"}
        except UartError as e:
            logger.exception("Failed to disconnect UART")
            raise EcuCommunicationError(str(e)) from e

    @staticmethod
    def send_command_to_ecu(
        db: Session,
        id: UUID,
        request: EcuPayloadSendRequest,
        session_id: str,
    ) -> dict:
        """Assemble payload, build frame and send via UART."""
        command = TxCommandService.get_by_id(db, id)

        data_bytes = bytearray()
        sorted_payloads = sorted(command.payloads, key=lambda p: p.sequence)

        for payload_meta in sorted_payloads:
            payload_value = request.payload.get(payload_meta.name)

            val_int = TxCmdValidator.validate_send_payload(payload_meta, payload_value)

            val_bytes = val_int.to_bytes(payload_meta.size, byteorder="big")
            data_bytes.extend(val_bytes)

        return EcuService._transmit(
            session_id=session_id,
            opcode=command.opcode,
            data=bytes(data_bytes),
            command_name=command.name,
            logged_data=request.payload,
        )

    @staticmethod
    def send_raw_to_ecu(request: EcuRawSendRequest, session_id: str) -> dict:
        """Send a complete frame typed by the user, after checking it is one build_frame would produce."""
        typed = bytes.fromhex(request.hex)
        if not typed.endswith(b"\x00"):
            typed += b"\x00"

        parsed = parse_frame(typed)
        if parsed is None:
            raise DomainValidationError("Not a valid COBS frame.")
        if not parsed.crc_ok:
            raise DomainValidationError(
                f"CRC16 mismatch: expected {calc_crc16_ccitt_false(parsed.raw_cmd):04X}."
            )
        # A zero byte left inside a COBS block decodes fine but would split the
        # frame on the ECU side, so only the canonical encoding is let through.
        if build_frame(parsed.cmd, parsed.data) != typed:
            raise DomainValidationError("Frame is not canonically COBS-encoded.")

        return EcuService._transmit(
            session_id=session_id,
            opcode=parsed.cmd,
            data=parsed.data,
            command_name="RAW",
            logged_data=None,
        )

    @staticmethod
    def _send_bytes(session_id: str, data: bytes) -> None:
        try:
            uart_pool.send_frame(session_id, data)
        except UartNotConnectedError as e:
            raise EcuNotConnectedError(str(e)) from e
        except UartError as e:
            raise EcuCommunicationError(f"Failed to send via UART: {e}") from e

    @staticmethod
    def send_free_text_to_ecu(request: EcuRawTextSendRequest, session_id: str) -> dict:
        """Write the typed text to UART terminated by CRLF: no COBS framing, no CRC16."""
        data = encode_free_text(request.text)
        EcuService._send_bytes(session_id, data)

        uart_pool.append_tx_log(
            session_id=session_id,
            raw_frame_hex=data.hex().upper(),
            parsed_data={
                "success": True,
                "command": "FREE TEXT",
                "data": {"text": request.text.rstrip("\r\n")},
                "message": "Free-style text sent with CRLF (no COBS/CRC)",
                "raw_cmd_hex": data.hex().upper(),
            },
        )

        return {"success": True, "message": "Command sent", "frame_hex": data.hex().upper()}

    @staticmethod
    def _transmit(
        session_id: str,
        opcode: int,
        data: bytes,
        command_name: str,
        logged_data: Optional[dict],
    ) -> dict:
        final_frame = build_frame(opcode, data)
        EcuService._send_bytes(session_id, final_frame)

        raw_cmd_bytes = opcode.to_bytes(1, byteorder="big") + data

        uart_pool.append_tx_log(
            session_id=session_id,
            raw_frame_hex=final_frame.hex().upper(),
            parsed_data={
                "success": True,
                "command": f"{command_name} (0x{opcode:02X})",
                "data": logged_data,
                "message": "Command sent successfully",
                "raw_cmd_hex": raw_cmd_bytes.hex().upper(),
            },
        )

        return {"success": True, "message": "Command sent", "frame_hex": final_frame.hex().upper()}

    @staticmethod
    def get_logs(session_id: str) -> List[EcuLogEntry]:
        """Console log tail for this operator's connected port."""
        entries = uart_pool.get_logs(session_id)
        if entries is None:
            entries = log_buffer.list_entries()
        return [
            EcuLogEntry(
                id=entry.id,
                direction=entry.direction,
                raw_frame_hex=entry.raw_frame_hex,
                parsed_data=entry.parsed_data,
                timestamp=entry.timestamp,
            )
            for entry in entries
        ]
