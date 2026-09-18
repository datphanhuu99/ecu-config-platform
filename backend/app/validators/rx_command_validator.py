from fastapi import HTTPException, status
from app.schemas.rx_command import RxCommandCreate


class RxCommandValidator:
    @staticmethod
    def validate_command(command: RxCommandCreate) -> None:
        """Validate an RxCommandCreate payload and all its nested structures."""
        if not (0 <= command.opcode <= 255):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Opcode must be an integer between 0 and 255 (got {command.opcode})."
            )

        if not command.name or not command.name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Command name cannot be empty."
            )

        RxCommandValidator.validate_payloads(command.payloads)

    @staticmethod
    def validate_payloads(payloads: list) -> None:
        """Validate payload list: uniqueness of names, type-specific requirements."""
        seen_payload_names = set()

        for idx, payload in enumerate(payloads):
            name = payload.name.strip() if payload.name else ""
            if not name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Payload at index {idx} has an empty name."
                )

            name_key = name.lower()
            if name_key in seen_payload_names:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Duplicate payload name found: '{payload.name}'. Payload names must be unique within a command."
                )
            seen_payload_names.add(name_key)

            p_type = payload.type.upper() if payload.type else ""
            if p_type not in ("INPUT", "SELECT"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Payload '{payload.name}' has invalid type '{payload.type}'. Must be 'INPUT' or 'SELECT'."
                )

            if p_type == "INPUT":
                if payload.size is None or payload.size < 1:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Payload '{payload.name}' of type INPUT must specify a size >= 1 byte."
                    )
                if payload.options and len(payload.options) > 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Payload '{payload.name}' of type INPUT cannot contain options."
                    )

            elif p_type == "SELECT":
                if not payload.options or len(payload.options) == 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Payload '{payload.name}' of type SELECT must contain at least one option."
                    )
                RxCommandValidator.validate_options(payload.name, payload.options)

    @staticmethod
    def validate_options(payload_name: str, options: list) -> None:
        """Validate options within a SELECT payload."""
        seen_option_names = set()

        for idx, opt in enumerate(options):
            name = opt.name.strip() if opt.name else ""
            if not name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Option at index {idx} in payload '{payload_name}' has an empty name."
                )

            name_key = name.lower()
            if name_key in seen_option_names:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Duplicate option name '{opt.name}' found in payload '{payload_name}'. Option names must be unique."
                )
            seen_option_names.add(name_key)

            if opt.size is None or opt.size < 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Option '{opt.name}' in payload '{payload_name}' must specify a size >= 1 byte."
                )

            if opt.bits and len(opt.bits) > 0:
                RxCommandValidator.validate_bits(payload_name, opt.name, opt.size, opt.bits)

    @staticmethod
    def validate_bits(payload_name: str, option_name: str, option_size: int, bits: list) -> None:
        """Validate bit definitions: capacity, uniqueness, non-overlapping positions."""
        capacity = option_size * 8
        seen_bit_names = set()
        occupied_bit_indices = set()

        for idx, bit in enumerate(bits):
            name = bit.name.strip() if bit.name else ""
            if not name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Bit field at index {idx} in option '{option_name}' of payload '{payload_name}' has an empty name."
                )

            name_key = name.lower()
            if name_key in seen_bit_names:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Duplicate bit name '{bit.name}' in option '{option_name}' of payload '{payload_name}'."
                )
            seen_bit_names.add(name_key)

            if bit.start_bit < 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Bit '{bit.name}' has invalid start_bit {bit.start_bit}. Must be >= 0."
                )

            if bit.length < 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Bit '{bit.name}' has invalid length {bit.length}. Must be >= 1."
                )

            if bit.start_bit + bit.length > capacity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Bit '{bit.name}' in option '{option_name}' exceeds capacity ({capacity} bits for {option_size} bytes)."
                )

            # Check overlapping bit ranges
            bit_indices = set(range(bit.start_bit, bit.start_bit + bit.length))
            overlap = occupied_bit_indices.intersection(bit_indices)
            if overlap:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Bit '{bit.name}' overlaps with existing bit fields at bit positions {sorted(overlap)}."
                )
            occupied_bit_indices.update(bit_indices)
