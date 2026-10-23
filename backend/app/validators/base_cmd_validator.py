from typing import Any, Optional
from app.core.exceptions import DomainValidationError


def max_uint_for_bytes(byte_size: int) -> int:
    """Return the maximum unsigned integer representable in `byte_size` bytes."""
    return (1 << (byte_size * 8)) - 1


def parse_uint_for_bytes(raw_value: Any, byte_size: int, *, error_message: str) -> int:
    """Parse a base-10 unsigned integer and verify it fits in `byte_size` bytes."""
    max_value = max_uint_for_bytes(byte_size)
    try:
        val = int(str(raw_value), 10)
        if val < 0 or val > max_value:
            raise ValueError()
        return val
    except ValueError:
        raise DomainValidationError(error_message)


def validate_command_header(opcode: int, name: Optional[str]) -> None:
    """Validate command opcode range (0..255) and non-empty command name."""
    if not (0 <= opcode <= 255):
        raise DomainValidationError(f"Opcode must be an integer between 0 and 255 (got {opcode}).")

    if not name or not name.strip():
        raise DomainValidationError("Command name cannot be empty.")


def ensure_non_empty_unique_name(
    raw_name: Optional[str],
    seen: set[str],
    *,
    empty_message: str,
    duplicate_message: str,
) -> None:
    """Validate that a name is non-empty after stripping and unique (case-insensitive) within `seen`."""
    cleaned = raw_name.strip() if raw_name else ""
    if not cleaned:
        raise DomainValidationError(empty_message)

    name_key = cleaned.lower()
    if name_key in seen:
        raise DomainValidationError(duplicate_message)
    seen.add(name_key)


class BaseCmdValidator:
    """
    Template validator for TX and RX commands.
    Owns the shared traversal: Command -> Payloads (INPUT/SELECT) -> Options.
    Subclasses only implement `_validate_input_payload` and `_validate_single_option`.
    """

    @classmethod
    def validate_command(cls, command: Any) -> None:
        validate_command_header(command.opcode, command.name)
        cls._validate_payloads(command.payloads)

    @classmethod
    def _validate_payloads(cls, payloads: list) -> None:
        seen_payload_names: set[str] = set()

        for idx, payload in enumerate(payloads):
            ensure_non_empty_unique_name(
                payload.name,
                seen_payload_names,
                empty_message=f"Payload at index {idx} has an empty name.",
                duplicate_message=(
                    f"Duplicate payload name found: '{payload.name}'. "
                    f"Payload names must be unique within a command."
                ),
            )

            payload_type = payload.type.value if hasattr(payload.type, "value") else str(payload.type)
            if payload_type == "INPUT":
                if getattr(payload, "options", None):
                    raise DomainValidationError(
                        f"Payload '{payload.name}' of type INPUT cannot contain options."
                    )
                cls._validate_input_payload(payload)

            elif payload_type == "SELECT":
                if not getattr(payload, "options", None):
                    raise DomainValidationError(
                        f"Payload '{payload.name}' of type SELECT must contain at least one option."
                    )
                cls._validate_options(payload)

    @classmethod
    def _validate_options(cls, payload: Any) -> None:
        seen_option_names: set[str] = set()

        for idx, opt in enumerate(payload.options):
            ensure_non_empty_unique_name(
                opt.name,
                seen_option_names,
                empty_message=f"Option at index {idx} in payload '{payload.name}' cannot be empty.",
                duplicate_message=(
                    f"Duplicate option name '{opt.name}' found in payload '{payload.name}'. "
                    f"Option names must be unique within a payload."
                ),
            )
            cls._validate_single_option(payload, opt)

    @classmethod
    def _validate_input_payload(cls, payload: Any) -> None:
        raise NotImplementedError

    @classmethod
    def _validate_single_option(cls, payload: Any, opt: Any) -> None:
        raise NotImplementedError
