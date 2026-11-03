from typing import Optional


def normalize_tags(raw: Optional[str]) -> Optional[str]:
    """Clean a comma-separated tag string: trim, lowercase, drop empties and
    duplicates, preserving first-seen order. Returns None if nothing is left,
    so an empty/garbage input is stored as NULL rather than "".
    """
    if raw is None:
        return None

    seen: set[str] = set()
    tags: list[str] = []
    for part in raw.split(","):
        tag = part.strip().lower()
        if not tag or tag in seen:
            continue
        seen.add(tag)
        tags.append(tag)

    return ",".join(tags) if tags else None
