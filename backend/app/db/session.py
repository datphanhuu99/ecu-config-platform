import logging
import os

from sqlmodel import Session, SQLModel, create_engine

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres_password@localhost:5432/ecu_config")
engine = create_engine(DATABASE_URL, echo=True)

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
