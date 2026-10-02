import copy

from app.services.commands.command_tree_builder import build_rx_command, build_tx_command
from app.utils.nested_sync import split_command_payload
from app.schemas.tx_command import TxCommandCreateWithPayloads


def test_build_tx_command_builds_tree_without_mutating_input():
    payloads = [
        {
            "name": "Mode", "type": "SELECT", "size": 1, "sequence": 1,
            "options": [{"name": "A", "value": "1"}],
        }
    ]
    snapshot = copy.deepcopy(payloads)

    command = build_tx_command({"opcode": 1, "name": "Cmd"}, payloads)

    assert payloads == snapshot
    assert [o.name for o in command.payloads[0].options] == ["A"]


def test_build_rx_command_builds_four_levels_and_keeps_ids():
    bit_id = "11111111-1111-1111-1111-111111111111"
    payloads = [
        {
            "name": "State", "type": "SELECT", "sequence": 1,
            "options": [
                {"name": "Flags", "size": 1, "bits": [{"id": bit_id, "name": "Run", "start_bit": 0}]}
            ],
        }
    ]
    snapshot = copy.deepcopy(payloads)

    command = build_rx_command({"opcode": 0x1A, "name": "Telemetry"}, payloads)

    assert payloads == snapshot
    assert str(command.payloads[0].options[0].bits[0].id) == bit_id


def test_split_command_payload_assigns_sequence_by_position():
    schema = TxCommandCreateWithPayloads.model_validate(
        {
            "opcode": 1,
            "name": "Cmd",
            "payloads": [
                {"name": "A", "type": "INPUT", "size": 1},
                {"name": "B", "type": "INPUT", "size": 1},
            ],
        }
    )

    command_data, payloads_data = split_command_payload(schema)

    assert "payloads" not in command_data
    assert [p["sequence"] for p in payloads_data] == [1, 2]
