import logging

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import get_settings

settings = get_settings()
engine = create_engine(settings.database_url, echo=settings.sql_echo)

def init_db():
    logger = logging.getLogger(__name__)
    try:
        logger.info("Initializing database schema...")
        SQLModel.metadata.create_all(engine)
        logger.info("Database schema initialized successfully.")
    except Exception as e:
        logger.warning("Database initialization failed: %s", e)

def get_session():
    with Session(engine) as session:
        yield session
