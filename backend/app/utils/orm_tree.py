from typing import Any, Callable, Optional
from uuid import UUID

from pydantic import BaseModel

NestedHandler = Callable[[Any, list[dict]], None]


def split_command_payload(payload: BaseModel) -> tuple[dict, list[dict]]:
    """Split a create/update schema into command fields and ordered payload dicts."""
    command_data = payload.model_dump(exclude={"payloads"})
    payloads_data = payload.model_dump().get("payloads", [])
    for idx, p_data in enumerate(payloads_data):
        p_data["sequence"] = idx + 1
    return command_data, payloads_data


def set_fields(obj: Any, data: dict) -> None:
    """Assign known attributes from `data`, never touching `id`."""
    for key, value in data.items():
        if key != "id" and hasattr(obj, key):
            setattr(obj, key, value)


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
