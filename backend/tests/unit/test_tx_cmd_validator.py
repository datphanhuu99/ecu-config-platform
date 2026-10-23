import pytest
from app.core.exceptions import DomainValidationError
from app.models.tx_command import TxPayload, TxPayloadType
from app.schemas.tx_command import TxCommandCreateWithPayloads, TxPayloadCreate, TxPayloadOptionCreate
from app.validators import TxCmdValidator


def _make_cmd(payloads: list[TxPayloadCreate], *, opcode: int = 0x10, name: str = "TestCmd") -> TxCommandCreateWithPayloads:
    return TxCommandCreateWithPayloads(opcode=opcode, name=name, payloads=payloads)


def test_validate_command_rejects_empty_command_name():
    cmd = _make_cmd([], name="   ")
    with pytest.raises(DomainValidationError) as exc_info:
        TxCmdValidator.validate_command(cmd)
    assert "Command name cannot be empty" in exc_info.value.message


def test_validate_command_rejects_empty_payload_name():
    cmd = _make_cmd([TxPayloadCreate(name="   ", size=1, type=TxPayloadType.INPUT)])
    with pytest.raises(DomainValidationError) as exc_info:
        TxCmdValidator.validate_command(cmd)
    assert "Payload at index 0 has an empty name" in exc_info.value.message


def test_validate_command_rejects_select_without_options():
    cmd = _make_cmd([TxPayloadCreate(name="Mode", size=1, type=TxPayloadType.SELECT, options=[])])
    with pytest.raises(DomainValidationError) as exc_info:
        TxCmdValidator.validate_command(cmd)
    assert "must contain at least one option" in exc_info.value.message


def test_validate_command_rejects_input_with_options():
    cmd = _make_cmd([
        TxPayloadCreate(
            name="Speed",
            size=1,
            type=TxPayloadType.INPUT,
            options=[TxPayloadOptionCreate(name="Fast", value="10")],
        )
    ])
    with pytest.raises(DomainValidationError) as exc_info:
        TxCmdValidator.validate_command(cmd)
    assert "cannot contain options" in exc_info.value.message


def test_validate_command_allows_duplicate_option_values():
    """Verify that options with different names but identical values are allowed."""
    cmd = _make_cmd([
        TxPayloadCreate(
            name="Mode",
            size=1,
            type=TxPayloadType.SELECT,
            options=[
                TxPayloadOptionCreate(name="STOP", value="0"),
                TxPayloadOptionCreate(name="OFF", value="0"),
                TxPayloadOptionCreate(name="RUN", value="1"),
            ],
        )
    ])
    # Should not raise any exception
    TxCmdValidator.validate_command(cmd)


def test_validate_command_rejects_duplicate_option_names():
    """Verify that options with duplicate names in the same payload raise DomainValidationError."""
    cmd = _make_cmd([
        TxPayloadCreate(
            name="Mode",
            size=1,
            type=TxPayloadType.SELECT,
            options=[
                TxPayloadOptionCreate(name="OFF", value="0"),
                TxPayloadOptionCreate(name="off", value="1"),
            ],
        )
    ])
    with pytest.raises(DomainValidationError) as exc_info:
        TxCmdValidator.validate_command(cmd)
    assert "Duplicate option name" in exc_info.value.message


def test_validate_command_rejects_empty_option_name():
    """Verify that options with empty names raise DomainValidationError."""
    cmd = _make_cmd([
        TxPayloadCreate(
            name="Mode",
            size=1,
            type=TxPayloadType.SELECT,
            options=[
                TxPayloadOptionCreate(name="   ", value="0"),
            ],
        )
    ])
    with pytest.raises(DomainValidationError) as exc_info:
        TxCmdValidator.validate_command(cmd)
    assert "cannot be empty" in exc_info.value.message


def test_validate_command_rejects_out_of_range_option_value():
    """Verify that option values exceeding size limit raise DomainValidationError."""
    cmd = _make_cmd([
        TxPayloadCreate(
            name="ByteField",
            size=1,
            type=TxPayloadType.SELECT,
            options=[
                TxPayloadOptionCreate(name="MAX", value="255"),
                TxPayloadOptionCreate(name="TOO_BIG", value="256"),
            ],
        )
    ])
    with pytest.raises(DomainValidationError) as exc_info:
        TxCmdValidator.validate_command(cmd)
    assert "Must be an unsigned integer" in exc_info.value.message


def test_validate_command_unique_payload_names_is_case_insensitive():
    cmd = _make_cmd([
        TxPayloadCreate(name="Speed", size=1, type=TxPayloadType.INPUT),
        TxPayloadCreate(name=" speed ", size=1, type=TxPayloadType.INPUT),
    ])
    with pytest.raises(DomainValidationError) as exc_info:
        TxCmdValidator.validate_command(cmd)
    assert "Duplicate payload name" in exc_info.value.message


def test_validate_command_rejects_hex_option_value():
    cmd = _make_cmd([
        TxPayloadCreate(
            name="Mode",
            size=1,
            type=TxPayloadType.SELECT,
            options=[TxPayloadOptionCreate(name="ON", value="0x01")],
        )
    ])
    with pytest.raises(DomainValidationError):
        TxCmdValidator.validate_command(cmd)


def _send_meta(**kwargs):
    return TxPayload(name="Speed", type=TxPayloadType.INPUT, size=1, sequence=1, **kwargs)


def test_validate_send_payload_accepts_decimal():
    assert TxCmdValidator.validate_send_payload(_send_meta(), "10") == 10


def test_validate_send_payload_rejects_hex():
    with pytest.raises(DomainValidationError):
        TxCmdValidator.validate_send_payload(_send_meta(), "0x01")
