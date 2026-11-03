from typing import List

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.db.session import get_session
from app.services.tags_service import TagService

router = APIRouter()


@router.get("/", response_model=List[str])
def get_tags(db: Session = Depends(get_session)):
    """Every distinct tag used across TX and RX commands, for the tag input's autocomplete."""
    return TagService.get_distinct_tags(db)
