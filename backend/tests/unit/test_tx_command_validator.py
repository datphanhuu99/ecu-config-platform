import pytest
from app.core.exceptions import DomainValidationError
from app.models.tx_command import TxPayloadType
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
