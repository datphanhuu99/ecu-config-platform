from app.models.rx_command import (
    RxCommand,
    RxPayload,
)
from app.ecu_communication.dispatcher.rx_registry import RxRegistry


def test_registry_find_exact_match():
    reg = RxRegistry()

    cmd = RxCommand(
        id=1,
        opcode=0x1A,
        name="Telemetry",
        payloads=[RxPayload(name="P1", sequence=1, type="INPUT", size=3)],
    )
    reg.sync_command(cmd)

    matched, warning = reg.find_command(0x1A, data_len=3)
    assert matched is not None
    assert matched.id == 1
    assert warning is None


def test_registry_warns_on_length_mismatch():
    reg = RxRegistry()

    cmd = RxCommand(
        id=1,
        opcode=0x1A,
        name="Telemetry",
        payloads=[RxPayload(name="P1", sequence=1, type="INPUT", size=4)],
    )
    reg.sync_command(cmd)

    # Received 2 bytes instead of 4
    matched, warning = reg.find_command(0x1A, data_len=2)
    assert matched is not None
    assert matched.id == 1
    assert warning is not None
    assert "received data length (2 bytes) does not match configured length (4 bytes)" in warning


def test_registry_multi_chip_support_same_opcode():
    reg = RxRegistry()

    # Chip A: 2 bytes
    cmd_chip_a = RxCommand(
        id=1,
        opcode=0x20,
        name="Status_ChipA",
        payloads=[RxPayload(name="Val", sequence=1, type="INPUT", size=2)],
    )
    # Chip B: 6 bytes
    cmd_chip_b = RxCommand(
        id=2,
        opcode=0x20,
        name="Status_ChipB",
        payloads=[RxPayload(name="Val", sequence=1, type="INPUT", size=6)],
    )

    reg.sync_command(cmd_chip_a)
    reg.sync_command(cmd_chip_b)

    # If incoming data is 6 bytes -> matches Chip B
    matched, warning = reg.find_command(0x20, data_len=6)
    assert matched is not None
    assert matched.id == 2
    assert matched.name == "Status_ChipB"
    assert warning is None

    # If incoming data is 2 bytes -> matches Chip A
    matched, warning = reg.find_command(0x20, data_len=2)
    assert matched is not None
    assert matched.id == 1
    assert matched.name == "Status_ChipA"
    assert warning is None


def test_registry_unregistered_opcode():
    reg = RxRegistry()
    matched, warning = reg.find_command(0xFF, data_len=2)
    assert matched is None
    assert warning is None


def test_registry_remove_command():
    reg = RxRegistry()

    cmd = RxCommand(
        id=5,
        opcode=0x50,
        name="ToRemove",
        payloads=[RxPayload(name="Val", sequence=1, type="INPUT", size=1)],
    )
    reg.sync_command(cmd)
    assert reg.find_command(0x50, 1)[0] is not None

    reg.remove_command(5)
    assert reg.find_command(0x50, 1)[0] is None
