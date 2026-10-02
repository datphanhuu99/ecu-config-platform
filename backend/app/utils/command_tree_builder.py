from app.models.rx_command import RxCommand, RxPayload, RxPayloadOption, RxPayloadOptionBit
from app.models.tx_command import TxCommand, TxPayload, TxPayloadOption
from app.utils.nested_sync import build_children, set_fields, sync_children


def _build_tx_options(payload: TxPayload, options: list[dict]) -> None:
    payload.options.extend(build_children(TxPayloadOption, options))


def _sync_tx_options(payload: TxPayload, options: list[dict]) -> None:
    sync_children(payload.options, options, TxPayloadOption)


def build_tx_command(command_data: dict, payloads_data: list[dict]) -> TxCommand:
    command = TxCommand(**command_data)
    command.payloads.extend(build_children(TxPayload, payloads_data, "options", _build_tx_options))
    return command


def apply_tx_update(command: TxCommand, command_data: dict, payloads_data: list[dict]) -> None:
    set_fields(command, command_data)
    sync_children(command.payloads, payloads_data, TxPayload, "options", _sync_tx_options)


def _build_rx_bits(option: RxPayloadOption, bits: list[dict]) -> None:
    option.bits.extend(build_children(RxPayloadOptionBit, bits))


def _build_rx_options(payload: RxPayload, options: list[dict]) -> None:
    payload.options.extend(build_children(RxPayloadOption, options, "bits", _build_rx_bits))


def _sync_rx_bits(option: RxPayloadOption, bits: list[dict]) -> None:
    sync_children(option.bits, bits, RxPayloadOptionBit)


def _sync_rx_options(payload: RxPayload, options: list[dict]) -> None:
    sync_children(payload.options, options, RxPayloadOption, "bits", _sync_rx_bits)


def build_rx_command(command_data: dict, payloads_data: list[dict]) -> RxCommand:
    command = RxCommand(**command_data)
    command.payloads.extend(build_children(RxPayload, payloads_data, "options", _build_rx_options))
    return command


def apply_rx_update(command: RxCommand, command_data: dict, payloads_data: list[dict]) -> None:
    set_fields(command, command_data)
    sync_children(command.payloads, payloads_data, RxPayload, "options", _sync_rx_options)
