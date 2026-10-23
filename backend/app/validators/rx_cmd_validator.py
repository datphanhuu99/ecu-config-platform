from typing import Any

from app.core.exceptions import DomainValidationError
from app.validators.base_cmd_validator import (
    BaseCmdValidator,
    ensure_non_empty_unique_name,
)


class RxCmdValidator(BaseCmdValidator):
    """RX-specific validation: byte size requirements and bitfield capacity/overlap checks."""

    @classmethod
    def _validate_input_payload(cls, payload: Any) -> None:
        if payload.size is None or payload.size < 1:
            raise DomainValidationError(
                f"Payload '{payload.name}' of type INPUT must specify a size >= 1 byte."
            )

    @classmethod
    def _validate_single_option(cls, payload: Any, opt: Any) -> None:
        if opt.size is None or opt.size < 1:
            raise DomainValidationError(
                f"Option '{opt.name}' in payload '{payload.name}' must specify a size >= 1 byte."
            )
        if opt.bits:
            cls._validate_bits(payload.name, opt.name, opt.size, opt.bits)

    @staticmethod
    def _validate_bits(payload_name: str, option_name: str, option_size: int, bits: list) -> None:
        """Validate bit definitions: each bit occupies exactly one position inside the option."""
        capacity = option_size * 8
        seen_bit_names: set[str] = set()
        occupied_bit_indices: set[int] = set()

        for idx, bit in enumerate(bits):
            ensure_non_empty_unique_name(
                bit.name,
                seen_bit_names,
                empty_message=f"Bit field at index {idx} in option '{option_name}' of payload '{payload_name}' has an empty name.",
                duplicate_message=f"Duplicate bit name '{bit.name}' in option '{option_name}' of payload '{payload_name}'.",
            )

            if bit.start_bit < 0:
                raise DomainValidationError(f"Bit '{bit.name}' has invalid start_bit {bit.start_bit}, must be >= 0.")

            if bit.start_bit >= capacity:
                raise DomainValidationError(
                    f"Bit '{bit.name}' in option '{option_name}' exceeds capacity ({capacity} bits for {option_size} bytes)."
                )

            if bit.start_bit in occupied_bit_indices:
                raise DomainValidationError(
                    f"Bit '{bit.name}' overlaps with an existing bit field at position {bit.start_bit}."
                )
            occupied_bit_indices.add(bit.start_bit)
