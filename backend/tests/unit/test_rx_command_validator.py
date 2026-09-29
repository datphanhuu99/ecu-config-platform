import pytest
from fastapi import HTTPException
from app.schemas.rx_command import (
    RxCommandCreate,
    RxPayloadCreate,
    RxPayloadOptionCreate,
    RxPayloadOptionBitCreate,
)
from app.validators.rx_command_validator import RxCommandValidator


def test_valid_rx_command_passes():
    cmd = RxCommandCreate(
        opcode=0x1A,
        name="Telemetry",
        description="Test telemetry command",
        payloads=[
            RxPayloadCreate(name="Speed", type="INPUT", size=2),
            RxPayloadCreate(
                name="Status",
                type="SELECT",
                options=[
                    RxPayloadOptionCreate(
                        name="Flags",
                        size=1,
                        bits=[
                            RxPayloadOptionBitCreate(name="Run", start_bit=0),
                            RxPayloadOptionBitCreate(name="Error", start_bit=1),
                            RxPayloadOptionBitCreate(name="Mode", start_bit=2),
                        ],
                    )
                ],
            ),
        ],
    )
    # Should not raise
    RxCommandValidator.validate_command(cmd)


def test_invalid_opcode_raises():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        RxCommandCreate(opcode=256, name="BadOpcode", payloads=[])


def test_empty_command_name_raises():
    cmd = RxCommandCreate(opcode=10, name="   ", payloads=[])
    with pytest.raises(HTTPException) as exc:
        RxCommandValidator.validate_command(cmd)
    assert exc.value.status_code == 400
    assert "Command name cannot be empty" in exc.value.detail


def test_duplicate_payload_name_raises():
    cmd = RxCommandCreate(
        opcode=10,
        name="Test",
        payloads=[
            RxPayloadCreate(name="Speed", type="INPUT", size=1),
            RxPayloadCreate(name="speed", type="INPUT", size=2),
        ],
    )
    with pytest.raises(HTTPException) as exc:
        RxCommandValidator.validate_command(cmd)
    assert exc.value.status_code == 400
    assert "Duplicate payload name found" in exc.value.detail


def test_invalid_payload_type_raises():
    cmd = RxCommandCreate(
        opcode=10,
        name="Test",
        payloads=[
            RxPayloadCreate(name="Field1", type="UNKNOWN", size=1),
        ],
    )
    with pytest.raises(HTTPException) as exc:
        RxCommandValidator.validate_command(cmd)
    assert exc.value.status_code == 400
    assert "invalid type" in exc.value.detail


def test_input_payload_missing_size_raises():
    cmd = RxCommandCreate(
        opcode=10,
        name="Test",
        payloads=[
            RxPayloadCreate(name="Field1", type="INPUT", size=None),
        ],
    )
    with pytest.raises(HTTPException) as exc:
        RxCommandValidator.validate_command(cmd)
    assert exc.value.status_code == 400
    assert "must specify a size >= 1 byte" in exc.value.detail


def test_input_payload_with_options_raises():
    cmd = RxCommandCreate(
        opcode=10,
        name="Test",
        payloads=[
            RxPayloadCreate(
                name="Field1",
                type="INPUT",
                size=2,
                options=[RxPayloadOptionCreate(name="Opt", size=1)],
            ),
        ],
    )
    with pytest.raises(HTTPException) as exc:
        RxCommandValidator.validate_command(cmd)
    assert exc.value.status_code == 400
    assert "cannot contain options" in exc.value.detail


def test_select_payload_empty_options_raises():
    cmd = RxCommandCreate(
        opcode=10,
        name="Test",
        payloads=[
            RxPayloadCreate(name="State", type="SELECT", options=[]),
        ],
    )
    with pytest.raises(HTTPException) as exc:
        RxCommandValidator.validate_command(cmd)
    assert exc.value.status_code == 400
    assert "must contain at least one option" in exc.value.detail


def test_select_duplicate_option_names_raises():
    cmd = RxCommandCreate(
        opcode=10,
        name="Test",
        payloads=[
            RxPayloadCreate(
                name="State",
                type="SELECT",
                options=[
                    RxPayloadOptionCreate(name="GroupA", size=1),
                    RxPayloadOptionCreate(name="groupa", size=1),
                ],
            ),
        ],
    )
    with pytest.raises(HTTPException) as exc:
        RxCommandValidator.validate_command(cmd)
    assert exc.value.status_code == 400
    assert "Duplicate option name" in exc.value.detail


def test_bits_capacity_exceeded_raises():
    cmd = RxCommandCreate(
        opcode=10,
        name="Test",
        payloads=[
            RxPayloadCreate(
                name="State",
                type="SELECT",
                options=[
                    RxPayloadOptionCreate(
                        name="Flags",
                        size=1,  # 8 bits capacity -> valid positions are 0..7
                        bits=[
                            RxPayloadOptionBitCreate(name="B1", start_bit=0),
                            RxPayloadOptionBitCreate(name="B2", start_bit=8),  # out of the 0..7 range
                        ],
                    ),
                ],
            ),
        ],
    )
    with pytest.raises(HTTPException) as exc:
        RxCommandValidator.validate_command(cmd)
    assert exc.value.status_code == 400
    assert "exceeds capacity" in exc.value.detail


def test_overlapping_bits_raises():
    cmd = RxCommandCreate(
        opcode=10,
        name="Test",
        payloads=[
            RxPayloadCreate(
                name="State",
                type="SELECT",
                options=[
                    RxPayloadOptionCreate(
                        name="Flags",
                        size=1,
                        bits=[
                            RxPayloadOptionBitCreate(name="B1", start_bit=2),
                            RxPayloadOptionBitCreate(name="B2", start_bit=2),  # same position as B1
                        ],
                    ),
                ],
            ),
        ],
    )
    with pytest.raises(HTTPException) as exc:
        RxCommandValidator.validate_command(cmd)
    assert exc.value.status_code == 400
    assert "overlaps with an existing bit field" in exc.value.detail
