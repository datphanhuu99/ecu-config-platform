from typing import Any, Callable, Optional
from uuid import UUID

from sqlmodel import Session

NestedSync = Callable[[Session, Any, list[dict]], None]


def sync_children(
    db: Session,
    collection: list,
    incoming: list[dict],
    model_cls: type,
    *,
    nested_key: Optional[str] = None,
    nested_sync: Optional[NestedSync] = None,
) -> None:
    """
    Reconcile an ORM child collection with incoming dicts, preserving IDs.
    Children missing from `incoming` are deleted; items with a known ID are updated;
    the rest are created. `incoming` is never mutated.
    """
    existing_by_id = {child.id: child for child in collection}
    incoming_ids = {UUID(str(item["id"])) for item in incoming if item.get("id")}

    for child in list(collection):
        if child.id not in incoming_ids:
            collection.remove(child)
            db.delete(child)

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
            nested_sync(db, child, nested_items)
