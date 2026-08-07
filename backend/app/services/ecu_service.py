from fastapi import HTTPException, status
from sqlmodel import Session
from app.dtos.ecu import EcuStatusResponse, EcuPortsResponse, EcuStatusData, EcuPayloadSendRequest
from app.ecu.connection.uart_client import uart_manager
from app.repositories import tx_command_repo
from app.ecu.protocol.frame_builder import build_frame
from app.models.tx_command import Payload, PayloadType

class EcuCommandValidator:
    @staticmethod
    def validate_send_payload(payload_meta: Payload, payload_value: any) -> int:
        if payload_value is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail=f"Missing value for payload '{payload_meta.name}'"
            )

        try:
            val_int = int(str(payload_value), 0)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail=f"Invalid value for '{payload_meta.name}'. Must be an integer."
            )

        if payload_meta.type == PayloadType.SELECT:
            valid_values = []
            for opt in payload_meta.options:
                try:
                    valid_values.append(int(str(opt.value), 0))
                except ValueError:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"Invalid configured option value '{opt.value}' for payload '{payload_meta.name}'."
                    )
                    
            if val_int not in valid_values:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, 
                    detail=f"Value {val_int} is not a valid option for '{payload_meta.name}'."
                )

        max_value = (1 << (payload_meta.size * 8)) - 1
        if val_int < 0 or val_int > max_value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail=f"Value {val_int} is out of range for '{payload_meta.name}'. Allowed: 0 to {max_value} ({payload_meta.size} bytes)."
            )

        return val_int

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

        return {"success": True, "message": "Command sent", "frame_hex": final_frame.hex().upper()}
