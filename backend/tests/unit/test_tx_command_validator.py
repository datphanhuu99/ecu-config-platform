import pytest
from app.core.exceptions import DomainValidationError
from app.models.tx_command import TxPayload, TxPayloadType
from app.schemas.tx_command import TxPayloadCreate, TxPayloadOptionCreate
from app.validators.tx_command_validator import TxCommandValidator


def test_validate_payload_options_allows_duplicate_values():
    """Verify that options with different names but identical values are allowed."""
    payloads = [
        TxPayloadCreate(
            name="Mode",
            size=1,
            type=TxPayloadType.SELECT,
            options=[
                TxPayloadOptionCreate(name="STOP", value="0"),
                TxPayloadOptionCreate(name="OFF", value="0"),
                TxPayloadOptionCreate(name="RUN", value="1"),
            ]
        )
    ]
    # Should not raise any exception
    TxCommandValidator.validate_payload_options(payloads)


def test_validate_payload_options_rejects_duplicate_names():
    """Verify that options with duplicate names in the same payload raise DomainValidationError."""
    payloads = [
        TxPayloadCreate(
            name="Mode",
            size=1,
            type=TxPayloadType.SELECT,
            options=[
                TxPayloadOptionCreate(name="OFF", value="0"),
                TxPayloadOptionCreate(name="off", value="1"),
            ]
        )
    ]
    with pytest.raises(DomainValidationError) as exc_info:
        TxCommandValidator.validate_payload_options(payloads)
    assert "Duplicate option name" in exc_info.value.message


def test_validate_payload_options_rejects_empty_name():
    """Verify that options with empty names raise DomainValidationError."""
    payloads = [
        TxPayloadCreate(
            name="Mode",
            size=1,
            type=TxPayloadType.SELECT,
            options=[
                TxPayloadOptionCreate(name="   ", value="0"),
            ]
        )
    ]
    with pytest.raises(DomainValidationError) as exc_info:
        TxCommandValidator.validate_payload_options(payloads)
    assert "cannot be empty" in exc_info.value.message


def test_validate_payload_options_rejects_out_of_range_value():
    """Verify that option values exceeding size limit raise DomainValidationError."""
    payloads = [
        TxPayloadCreate(
            name="ByteField",
            size=1,
            type=TxPayloadType.SELECT,
            options=[
                TxPayloadOptionCreate(name="MAX", value="255"),
                TxPayloadOptionCreate(name="TOO_BIG", value="256"),
            ]
        )
    ]
    with pytest.raises(DomainValidationError) as exc_info:
        TxCommandValidator.validate_payload_options(payloads)
    assert "Must be an unsigned integer" in exc_info.value.message


def test_validate_unique_payload_names_is_case_insensitive():
    payloads = [
        TxPayloadCreate(name="Speed", size=1, type=TxPayloadType.INPUT),
        TxPayloadCreate(name=" speed ", size=1, type=TxPayloadType.INPUT),
    ]
    with pytest.raises(DomainValidationError) as exc_info:
        TxCommandValidator.validate_unique_payload_names(payloads)
    assert "Duplicate payload name" in exc_info.value.message


def test_validate_payload_options_rejects_hex_value():
    payloads = [
        TxPayloadCreate(
            name="Mode",
            size=1,
            type=TxPayloadType.SELECT,
            options=[TxPayloadOptionCreate(name="ON", value="0x01")],
        )
    ]
    with pytest.raises(DomainValidationError):
        TxCommandValidator.validate_payload_options(payloads)


def _send_meta(**kwargs):
    return TxPayload(name="Speed", type=TxPayloadType.INPUT, size=1, sequence=1, **kwargs)


def test_validate_send_payload_accepts_decimal():
    assert TxCommandValidator.validate_send_payload(_send_meta(), "10") == 10


def test_validate_send_payload_rejects_hex():
    with pytest.raises(DomainValidationError):
        TxCommandValidator.validate_send_payload(_send_meta(), "0x01")
