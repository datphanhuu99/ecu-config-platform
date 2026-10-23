from uuid import UUID

import pytest
from sqlmodel import SQLModel, Session, create_engine
from sqlalchemy.pool import StaticPool

from app.models.rx_command import (
    RxCommand,
    RxPayload,
    RxPayloadOption,
    RxPayloadOptionBit,
)
from app.repositories import RxCmdRepo
from app.services.commands.command_tree_builder import apply_rx_update, build_rx_command


def _create_rx(db, command_data, payloads_data):
    command = build_rx_command(command_data, payloads_data)
    RxCmdRepo.save(db, command)
    return RxCmdRepo.get_command_by_id(db, command.id)


def _update_rx(db, command_id, command_data, payloads_data):
    command = RxCmdRepo.get_command_by_id(db, command_id)
    apply_rx_update(command, command_data, payloads_data)
    RxCmdRepo.save(db, command)
    return RxCmdRepo.get_command_by_id(db, command_id)


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_create_and_get_rx_command_4_levels(db_session):
    cmd_data = {"opcode": 0x1A, "name": "Telemetry", "description": "Motor stats"}
    payloads_data = [
        {
            "name": "RPM",
            "type": "INPUT",
            "size": 2,
            "sequence": 1,
            "options": [],
        },
        {
            "name": "State",
            "type": "SELECT",
            "sequence": 2,
            "options": [
                {
                    "name": "Flags",
                    "size": 1,
                    "bits": [
                        {"name": "Run", "start_bit": 0},
                        {"name": "Fault", "start_bit": 1},
                    ],
                }
            ],
        },
    ]

    created = _create_rx(db_session, cmd_data, payloads_data)
    assert created.id is not None
    assert created.opcode == 0x1A
    assert len(created.payloads) == 2

    # Verify eager loading
    fetched = RxCmdRepo.get_command_by_id(db_session, created.id)
    assert fetched is not None
    assert fetched.name == "Telemetry"
    assert len(fetched.payloads) == 2
    assert fetched.payloads[0].name == "RPM"
    assert fetched.payloads[1].name == "State"
    assert len(fetched.payloads[1].options) == 1
    assert fetched.payloads[1].options[0].name == "Flags"
    assert len(fetched.payloads[1].options[0].bits) == 2
    assert fetched.payloads[1].options[0].bits[0].name == "Run"
    assert fetched.payloads[1].options[0].bits[1].name == "Fault"


def test_update_deletes_omitted_option_and_bits(db_session):
    """
    Directly verifies the user's question: if a payload has 3 options,
    and update payload only has 2 options, the omitted option and its bits
    MUST be deleted from the database.
    """
    cmd_data = {"opcode": 0x20, "name": "MultiOptionCmd"}
    payloads_data = [
        {
            "name": "Group",
            "type": "SELECT",
            "sequence": 1,
            "options": [
                {"name": "Opt1", "size": 1, "bits": [{"name": "B1", "start_bit": 0}]},
                {"name": "Opt2", "size": 1, "bits": [{"name": "B2", "start_bit": 0}]},
                {"name": "Opt3", "size": 1, "bits": [{"name": "B3", "start_bit": 0}]},
            ],
        }
    ]

    created = _create_rx(db_session, cmd_data, payloads_data)
    opt1_id = created.payloads[0].options[0].id
    opt2_id = created.payloads[0].options[1].id
    opt3_id = created.payloads[0].options[2].id
    b3_id = created.payloads[0].options[2].bits[0].id

    # Verify 3 options exist
    assert len(created.payloads[0].options) == 3

    # Now update: only send Opt1 and Opt2 (Opt3 is omitted)
    updated_payloads_data = [
        {
            "id": created.payloads[0].id,
            "name": "Group",
            "type": "SELECT",
            "sequence": 1,
            "options": [
                {"id": opt1_id, "name": "Opt1_Renamed", "size": 1, "bits": []},
                {"id": opt2_id, "name": "Opt2", "size": 1, "bits": []},
            ],
        }
    ]

    updated = _update_rx(
        db_session, created.id, {"name": "UpdatedMultiOptionCmd"}, updated_payloads_data
    )

    assert updated is not None
    assert len(updated.payloads[0].options) == 2
    assert updated.payloads[0].options[0].name == "Opt1_Renamed"
    assert updated.payloads[0].options[1].name == "Opt2"

    # Query database directly to confirm Opt3 and its bit B3 are deleted
    assert db_session.get(RxPayloadOption, opt3_id) is None
    assert db_session.get(RxPayloadOptionBit, b3_id) is None


def test_delete_command_cascades_all(db_session):
    cmd_data = {"opcode": 0x30, "name": "ToDelete"}
    payloads_data = [
        {
            "name": "Field1",
            "type": "SELECT",
            "sequence": 1,
            "options": [
                {"name": "Opt1", "size": 1, "bits": [{"name": "B1", "start_bit": 0}]}
            ],
        }
    ]

    created = _create_rx(db_session, cmd_data, payloads_data)
    cmd_id = created.id
    p_id = created.payloads[0].id
    o_id = created.payloads[0].options[0].id
    b_id = created.payloads[0].options[0].bits[0].id

    # Delete
    deleted = RxCmdRepo.delete(db_session, cmd_id)
    assert deleted is True

    # Assert cascade
    assert db_session.get(RxCommand, cmd_id) is None
    assert db_session.get(RxPayload, p_id) is None
    assert db_session.get(RxPayloadOption, o_id) is None
    assert db_session.get(RxPayloadOptionBit, b_id) is None


def test_get_commands_orders_by_opcode_then_id_and_paginates(db_session):
    c_high = _create_rx(
        db_session,
        {"id": UUID("00000000-0000-0000-0000-000000000003"), "opcode": 0x30, "name": "High"},
        [],
    )
    c_mid_b = _create_rx(
        db_session,
        {"id": UUID("00000000-0000-0000-0000-000000000002"), "opcode": 0x15, "name": "MidB"},
        [],
    )
    c_mid_a = _create_rx(
        db_session,
        {"id": UUID("00000000-0000-0000-0000-000000000001"), "opcode": 0x15, "name": "MidA"},
        [],
    )
    c_low = _create_rx(
        db_session,
        {"id": UUID("00000000-0000-0000-0000-000000000004"), "opcode": 0x02, "name": "Low"},
        [],
    )

    expected_order = [c_low.id, c_mid_a.id, c_mid_b.id, c_high.id]
    assert [c.id for c in RxCmdRepo.get_commands(db_session)] == expected_order

    _update_rx(db_session, c_mid_a.id, {"name": "MidA_Updated"}, [])
    page_1 = RxCmdRepo.get_commands(db_session, offset=0, limit=2)
    page_2 = RxCmdRepo.get_commands(db_session, offset=2, limit=2)
    assert [c.id for c in page_1] == expected_order[:2]
    assert [c.id for c in page_2] == expected_order[2:]
