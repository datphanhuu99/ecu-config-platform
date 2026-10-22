from typing import List
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ActionResponse(BaseModel):
    success: bool
    message: str


# Caps one request so a runaway client cannot lock the whole table in one go.
BULK_DELETE_MAX_IDS = 500


class BulkDeleteRequest(BaseModel):
    ids: List[UUID] = Field(min_length=1, max_length=BULK_DELETE_MAX_IDS)

    @field_validator("ids")
    @classmethod
    def ids_must_be_unique(cls, ids: List[UUID]) -> List[UUID]:
        if len(set(ids)) != len(ids):
            raise ValueError("ids must not contain duplicates")
        return ids
