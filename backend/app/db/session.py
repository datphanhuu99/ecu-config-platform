import logging
import os

from sqlmodel import Session, SQLModel, create_engine

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres_password@db:5432/ecu_config")
engine = create_engine(DATABASE_URL, echo=True)

def init_db():
    logger = logging.getLogger("ecu_backend")
    try:
        # Automatically create all tables based on defined models
        # Includes: TxCommand, Payload, PayloadOption...
        logger.info("Initializing database schema...")
        SQLModel.metadata.create_all(engine)
        logger.info("Database schema initialized successfully.")
    except Exception as e:
        logger.warning(f"Database initialization failed: {e!s}")

def get_session():
    with Session(engine) as session:
        yield session
