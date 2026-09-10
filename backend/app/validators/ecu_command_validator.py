from fastapi import HTTPException, status
from app.models.tx_command import TxPayload, TxPayloadType

class EcuCommandValidator:
    @staticmethod
    def validate_send_payload(payload_meta: TxPayload, payload_value: any) -> int:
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

        if payload_meta.type == TxPayloadType.SELECT:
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
