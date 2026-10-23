import copy
from uuid import UUID

import pytest
from sqlmodel import SQLModel, Session, create_engine
from sqlalchemy.pool import StaticPool

from app.repositories import TxCmdRepo
from app.services.commands.command_tree_builder import apply_tx_update, build_tx_command


def _update_tx(db, command_id, command_data, payloads_data):
    command = TxCmdRepo.get_command_by_id(db, command_id)
    apply_tx_update(command, command_data, payloads_data)
    TxCmdRepo.save(db, command)
    return TxCmdRepo.get_command_by_id(db, command_id)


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


def _create(db):
    command = build_tx_command(
        {"opcode": 1, "name": "Cmd", "description": "d"},
        [
            {
                "name": "Mode", "type": "SELECT", "size": 1, "sequence": 1,
                "options": [{"name": "A", "value": "1"}, {"name": "B", "value": "2"}],
            },
            {"name": "Speed", "type": "INPUT", "size": 1, "sequence": 2, "options": []},
        ],
    )
    TxCmdRepo.save(db, command)
    return TxCmdRepo.get_command_by_id(db, command.id)


def _payload_dict(payload, **overrides):
    data = {"id": payload.id, "name": payload.name, "type": payload.type, "size": payload.size, "sequence": payload.sequence}
    data.update(overrides)
    return data


def test_update_keeps_ids_updates_deletes_and_creates(db_session):
    created = _create(db_session)
    mode, speed = sorted(created.payloads, key=lambda p: p.sequence)
    option_a = next(o for o in mode.options if o.name == "A")
    mode_id, option_a_id = mode.id, option_a.id

    incoming = [
        _payload_dict(
            mode,
            name="Mode2",
            options=[
                {"id": option_a_id, "name": "A2", "value": "1"},
                {"name": "C", "value": "3"},
            ],
        ),
        {"name": "New", "type": "INPUT", "size": 1, "sequence": 3, "options": []},
    ]
    snapshot = copy.deepcopy(incoming)

    updated = _update_tx(
        db_session, created.id, {"name": "Cmd2"}, incoming
    )

    assert incoming == snapshot
    assert updated.name == "Cmd2"
    by_seq = sorted(updated.payloads, key=lambda p: p.sequence)
    assert [p.name for p in by_seq] == ["Mode2", "New"]
    assert by_seq[0].id == mode_id
    assert speed.id not in {p.id for p in updated.payloads}
    options = {o.name: o for o in by_seq[0].options}
    assert set(options) == {"A2", "C"}
    assert options["A2"].id == option_a_id


def test_update_accepts_string_ids(db_session):
    created = _create(db_session)
    mode = next(p for p in created.payloads if p.name == "Mode")

    updated = _update_tx(
        db_session, created.id, {}, [_payload_dict(mode, id=str(mode.id), name="Renamed", options=[])]
    )

    assert [(p.id, p.name) for p in updated.payloads] == [(mode.id, "Renamed")]


def test_get_commands_orders_by_opcode_then_id_and_paginates(db_session):
    c_high = build_tx_command(
        {"id": UUID("00000000-0000-0000-0000-000000000003"), "opcode": 0x20, "name": "High"},
        [],
    )
    c_mid_b = build_tx_command(
        {"id": UUID("00000000-0000-0000-0000-000000000002"), "opcode": 0x10, "name": "MidB"},
        [],
    )
    c_mid_a = build_tx_command(
        {"id": UUID("00000000-0000-0000-0000-000000000001"), "opcode": 0x10, "name": "MidA"},
        [],
    )
    c_low = build_tx_command(
        {"id": UUID("00000000-0000-0000-0000-000000000004"), "opcode": 0x05, "name": "Low"},
        [],
    )
    for cmd in (c_high, c_mid_b, c_mid_a, c_low):
        TxCmdRepo.save(db_session, cmd)

    expected_order = [c_low.id, c_mid_a.id, c_mid_b.id, c_high.id]
    assert [c.id for c in TxCmdRepo.get_commands(db_session)] == expected_order

    _update_tx(db_session, c_mid_a.id, {"name": "MidA_Updated"}, [])
    page_1 = TxCmdRepo.get_commands(db_session, offset=0, limit=2)
    page_2 = TxCmdRepo.get_commands(db_session, offset=2, limit=2)
    assert [c.id for c in page_1] == expected_order[:2]
    assert [c.id for c in page_2] == expected_order[2:]
