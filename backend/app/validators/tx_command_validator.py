from typing import Any

from app.core.exceptions import DomainValidationError, InvalidConfigurationError
from app.models.tx_command import TxPayload, TxPayloadType


class TxCommandValidator:
    """
    Rules shared by all TX validation: names are compared ignoring case and surrounding
    spaces, and numeric values are plain unsigned decimal integers (no 0x prefix).
    """

    @staticmethod
    def validate_unique_payload_names(payloads: list):
        """Validate that all payloads within a command have unique names."""
        names = set()
        for p in payloads:
            name_key = p.name.strip().lower()
            if name_key in names:
                raise DomainValidationError(
                    f"Duplicate payload name found: '{p.name}'. Payload names must be unique within a command."
                )
            names.add(name_key)

    @staticmethod
    def validate_payload_options(payloads: list):
        """Validate that options value does not exceed the allowed payload byte size."""
        for p in payloads:
            max_value = (1 << (p.size * 8)) - 1     # Calculate max unsigned integer for the given byte size

            if p.type == TxPayloadType.SELECT:
                seen_names = set()
                for opt in p.options:
                    try:
                        val = int(str(opt.value), 10)
                        if val < 0 or val > max_value:
                            raise ValueError()
                    except ValueError:
                        raise DomainValidationError(
                            f"Option '{opt.name}' in payload '{p.name}' has invalid value '{opt.value}'. "
                            f"Must be an unsigned integer between 0 and {max_value} (size: {p.size} bytes)."
                        )

                    opt_name_key = opt.name.strip().lower() if opt.name else ""
                    if not opt_name_key:
                        raise DomainValidationError(f"Option name in payload '{p.name}' cannot be empty.")

                    if opt_name_key in seen_names:
                        raise DomainValidationError(
                            f"Duplicate option name '{opt.name}' found in payload '{p.name}'. "
                            f"Option names must be unique within a payload."
                        )
                    seen_names.add(opt_name_key)
            elif p.type == TxPayloadType.INPUT and getattr(p, "value", None) is not None and str(p.value).strip() != "":
                try:
                    val = int(str(p.value), 10)
                    if val < 0 or val > max_value:
                        raise ValueError()
                except ValueError:
                    raise DomainValidationError(
                        f"Value '{p.value}' in payload '{p.name}' is invalid. "
                        f"Must be an unsigned integer between 0 and {max_value} (size: {p.size} bytes)."
                    )

    @staticmethod
    def validate_send_payload(payload_meta: TxPayload, payload_value: Any) -> int:
        """Validate a single send-time payload value against its schema; returns the parsed int."""
        if payload_value is None:
            raise DomainValidationError(f"Missing value for payload '{payload_meta.name}'")

        try:
            val_int = int(str(payload_value), 10)
        except ValueError:
            raise DomainValidationError(f"Invalid value for '{payload_meta.name}'. Must be an integer.")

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

        max_value = (1 << (payload_meta.size * 8)) - 1
        if val_int < 0 or val_int > max_value:
            raise DomainValidationError(
                f"Value {val_int} is out of range for '{payload_meta.name}'. "
                f"Allowed: 0 to {max_value} ({payload_meta.size} bytes)."
            )

        return val_int
