from app.models.rx_command import (
    RxCommand,
    RxPayload,
    RxPayloadOption,
    RxPayloadOptionBit,
)
from app.ecu_communication.dispatcher.rx_payload_parser import parse_rx_payload


def test_parse_input_fields_big_endian():
    cmd = RxCommand(
        id=1,
        opcode=0x10,
        name="Telemetry",
        payloads=[
            RxPayload(id=1, name="ByteVal", sequence=1, type="INPUT", size=1),
            RxPayload(id=2, name="WordVal", sequence=2, type="INPUT", size=2),
            RxPayload(id=3, name="DwordVal", sequence=3, type="INPUT", size=4),
        ],
    )
    # 0x05 (5), 0x01 0x02 (258), 0x00 0x01 0x00 0x02 (65538)
    data = bytes([0x05, 0x01, 0x02, 0x00, 0x01, 0x00, 0x02])

    result = parse_rx_payload(data, cmd)

    assert result["ByteVal"] == 5
    assert result["WordVal"] == 258
    assert result["DwordVal"] == 65538


def test_parse_select_with_and_without_bits():
    cmd = RxCommand(
        id=2,
        opcode=0x20,
        name="MotorState",
        payloads=[
            RxPayload(
                id=1,
                name="MotorInfo",
                sequence=1,
                type="SELECT",
                options=[
                    RxPayloadOption(id=10, name="RawId", size=1, bits=[]),
                    RxPayloadOption(
                        id=11,
                        name="Flags",
                        size=1,
                        bits=[
                            RxPayloadOptionBit(id=101, name="Enable", start_bit=0),
                            RxPayloadOptionBit(id=102, name="Fault", start_bit=1),
                            RxPayloadOptionBit(id=103, name="Latched", start_bit=3),
                        ],
                    ),
                ],
            ),
        ],
    )
    # RawId = 0x42 (66)
    # Flags = 0x0D = binary 0000 1101
    # - Enable (bit 0): 1
    # - Fault (bit 1): 0
    # - Latched (bit 3): 1 -> positions may be non-contiguous, bit 2 is simply not mapped
    data = bytes([0x42, 0x0D])

    result = parse_rx_payload(data, cmd)

    assert result["MotorInfo"]["RawId"] == 66
    assert result["MotorInfo"]["Flags"]["Enable"] == 1
    assert result["MotorInfo"]["Flags"]["Fault"] == 0
    assert result["MotorInfo"]["Flags"]["Latched"] == 1


def test_parse_unexpected_end_of_data():
    cmd = RxCommand(
        id=4,
        opcode=0x40,
        name="Config",
        payloads=[
            RxPayload(id=1, name="P1", sequence=1, type="INPUT", size=2),
            RxPayload(id=2, name="P2", sequence=2, type="INPUT", size=2),
        ],
    )
    data = bytes([0x00, 0x01])  # Only 2 bytes, but P2 needs 2 more bytes

    result = parse_rx_payload(data, cmd)
    assert result["P1"] == 1
    assert result["P2"] is None
    assert "_error" in result
