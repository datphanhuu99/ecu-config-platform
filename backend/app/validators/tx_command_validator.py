from fastapi import HTTPException, status
from app.models.tx_command import TxPayloadType

class TxCommandValidator:
    @staticmethod
    def validate_unique_payload_names(payloads: list):
        """Validate that all payloads within a command have unique names."""
        names = set()
        for p in payloads:
            if p.name in names:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Duplicate payload name found: '{p.name}'. Payload names must be unique within a command."
                )
            names.add(p.name)

    @staticmethod
    def validate_payload_options(payloads: list):
        """Validate that options value does not exceed the allowed payload byte size."""
        for p in payloads:
            max_value = (1 << (p.size * 8)) - 1     # Calculate max unsigned integer for the given byte size
            
            if p.type == TxPayloadType.SELECT:
                seen_values = set()
                for opt in p.options:
                    try:
                        # Force purely decimal input validation
                        val = int(opt.value)
                        if val < 0 or val > max_value:
                            raise ValueError()
                    except ValueError:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Option '{opt.name}' in payload '{p.name}' has invalid value '{opt.value}'. "
                                    f"Must be an unsigned integer between 0 and {max_value} (size: {p.size} bytes)."
                        )

                    if val in seen_values:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Duplicate value '{opt.value}' found in payload '{p.name}'. "
                                    f"Option values must be unique within a payload."
                        )
                    seen_values.add(val)
            elif p.type == TxPayloadType.INPUT and getattr(p, "value", None) is not None and str(p.value).strip() != "":
                try:
                    # Force purely decimal input validation
                    val = int(p.value)
                    if val < 0 or val > max_value:
                        raise ValueError()
                except ValueError:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Value '{p.value}' in payload '{p.name}' is invalid. "
                               f"Must be an unsigned integer between 0 and {max_value} (size: {p.size} bytes)."
                    )
