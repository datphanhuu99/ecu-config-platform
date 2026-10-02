from typing import Any, Callable, Optional
from uuid import UUID

from pydantic import BaseModel

from app.models.rx_command import RxCommand, RxPayload, RxPayloadOption, RxPayloadOptionBit
from app.models.tx_command import TxCommand, TxPayload, TxPayloadOption

NestedHandler = Callable[[Any, list[dict]], None]


def split_command_payload(payload: BaseModel) -> tuple[dict, list[dict]]:
    """Split a create/update schema into command fields and ordered payload dicts."""
    command_data = payload.model_dump(exclude={"payloads"})
    payloads_data = payload.model_dump().get("payloads", [])
    for idx, p_data in enumerate(payloads_data):
        p_data["sequence"] = idx + 1
    return command_data, payloads_data


def build_children(
    model_cls: type,
    items: list[dict],
    nested_key: Optional[str] = None,
    nested_build: Optional[NestedHandler] = None,
) -> list:
    """Build new ORM children from dicts, preserving any incoming `id`. `items` is not mutated."""
    children = []
    for item in items:
        data = dict(item)
        nested_items = data.pop(nested_key, []) if nested_key else []
        child = model_cls(**data)
        if nested_build is not None:
            nested_build(child, nested_items)
        children.append(child)
    return children


def sync_children(
    collection: list,
    incoming: list[dict],
    model_cls: type,
    nested_key: Optional[str] = None,
    nested_sync: Optional[NestedHandler] = None,
) -> None:
    """
    Reconcile an ORM child collection with incoming dicts, preserving IDs.
    Children missing from `incoming` are removed (the models' delete-orphan cascade
    deletes them); items with a known ID are updated; the rest are created.
    """
    existing_by_id = {child.id: child for child in collection}
    incoming_ids = {UUID(str(item["id"])) for item in incoming if item.get("id")}

    for child in list(collection):
        if child.id not in incoming_ids:
            collection.remove(child)

    for item in incoming:
        data = dict(item)
        nested_items = data.pop(nested_key, []) if nested_key else []
        raw_id = data.pop("id", None)
        child = existing_by_id.get(UUID(str(raw_id))) if raw_id else None

        if child is not None:
            for key, value in data.items():
                if hasattr(child, key):
                    setattr(child, key, value)
        else:
            child = model_cls(**data)
            collection.append(child)

        if nested_sync is not None:
            nested_sync(child, nested_items)


def _set_fields(obj: Any, data: dict) -> None:
    for key, value in data.items():
        if key != "id" and hasattr(obj, key):
            setattr(obj, key, value)


def _build_tx_options(payload: TxPayload, options: list[dict]) -> None:
    payload.options.extend(build_children(TxPayloadOption, options))


def _sync_tx_options(payload: TxPayload, options: list[dict]) -> None:
    sync_children(payload.options, options, TxPayloadOption)


def build_tx_command(command_data: dict, payloads_data: list[dict]) -> TxCommand:
    command = TxCommand(**command_data)
    command.payloads.extend(build_children(TxPayload, payloads_data, "options", _build_tx_options))
    return command


def apply_tx_update(command: TxCommand, command_data: dict, payloads_data: list[dict]) -> None:
    _set_fields(command, command_data)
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
    _set_fields(command, command_data)
    sync_children(command.payloads, payloads_data, RxPayload, "options", _sync_rx_options)
