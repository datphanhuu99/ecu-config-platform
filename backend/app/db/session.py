import logging

from sqlmodel import Session, SQLModel, create_engine

from app import models  # noqa: F401 - import side effect registers all tables on SQLModel.metadata
from app.core.config import get_settings

settings = get_settings()
engine = create_engine(settings.database_url, echo=settings.sql_echo)

def init_db():
    logger = logging.getLogger(__name__)
    logger.info("Initializing database schema...")
    try:
        SQLModel.metadata.create_all(engine)
    except Exception:
        logger.exception("Database initialization failed")
        raise
    logger.info("Database schema initialized successfully.")

def get_session():
    with Session(engine) as session:
        yield session
