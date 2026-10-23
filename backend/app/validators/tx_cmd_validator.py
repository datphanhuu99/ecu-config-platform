from typing import Any

from app.core.exceptions import DomainValidationError, InvalidConfigurationError
from app.models.tx_command import TxPayload, TxPayloadType
from app.validators.base_cmd_validator import (
    BaseCmdValidator,
    max_uint_for_bytes,
    parse_uint_for_bytes,
)


class TxCmdValidator(BaseCmdValidator):
    """
    Rules shared by all TX validation: names are compared ignoring case and surrounding
    spaces, and numeric values are plain unsigned decimal integers (no 0x prefix).
    """

    @classmethod
    def _validate_input_payload(cls, payload: Any) -> None:
        if getattr(payload, "value", None) is not None and str(payload.value).strip() != "":
            max_value = max_uint_for_bytes(payload.size)
            parse_uint_for_bytes(
                payload.value,
                payload.size,
                error_message=(
                    f"Value '{payload.value}' in payload '{payload.name}' is invalid. "
                    f"Must be an unsigned integer between 0 and {max_value} (size: {payload.size} bytes)."
                ),
            )

    @classmethod
    def _validate_single_option(cls, payload: Any, opt: Any) -> None:
        max_value = max_uint_for_bytes(payload.size)
        parse_uint_for_bytes(
            opt.value,
            payload.size,
            error_message=(
                f"Option '{opt.name}' in payload '{payload.name}' has invalid value '{opt.value}'. "
                f"Must be an unsigned integer between 0 and {max_value} (size: {payload.size} bytes)."
            ),
        )

    @staticmethod
    def validate_send_payload(payload_meta: TxPayload, payload_value: Any) -> int:
        """Validate a single send-time payload value against its schema; returns the parsed int."""
        if payload_value is None:
            raise DomainValidationError(f"Missing value for payload '{payload_meta.name}'")

        try:
            val_int = int(str(payload_value), 10)
        except ValueError:
            raise DomainValidationError(f"Invalid value for '{payload_meta.name}', must be an integer.")

        if payload_meta.type == TxPayloadType.SELECT:
            valid_values = []
            for opt in payload_meta.options:
                try:
                    valid_values.append(int(str(opt.value), 10))
                except ValueError:
                    raise InvalidConfigurationError(
                        f"Invalid configured option value '{opt.value}' for payload '{payload_meta.name}'."
                    )

            if val_int not in valid_values:
                raise DomainValidationError(f"Value {val_int} is not a valid option for '{payload_meta.name}'.")

        max_value = max_uint_for_bytes(payload_meta.size)
        return parse_uint_for_bytes(
            val_int,
            payload_meta.size,
            error_message=(
                f"Value {val_int} is out of range for '{payload_meta.name}'. "
                f"Allowed: 0 to {max_value} ({payload_meta.size} bytes)."
            ),
        )
