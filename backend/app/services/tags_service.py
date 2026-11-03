from collections import Counter
from typing import List

from sqlmodel import Session

from app.repositories import RxCmdRepo, TxCmdRepo


class TagService:

    @staticmethod
    def get_distinct_tags(db: Session) -> List[str]:
        """Every distinct tag used across TX and RX commands — the shared
        suggestion pool for the tag input's autocomplete, ordered by usage
        frequency (most common first, alphabetical tiebreak) so the most
        popular tags surface first in both the autocomplete and the
        tag-filter bar."""
        raw_values = TxCmdRepo.get_raw_tags(db) + RxCmdRepo.get_raw_tags(db)

        counts: Counter[str] = Counter()
        for raw in raw_values:
            for tag in raw.split(","):
                cleaned = tag.strip().lower()
                if cleaned:
                    counts[cleaned] += 1

        return [tag for tag, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
