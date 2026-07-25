import logging
import os

from sqlalchemy import text
from sqlmodel import Session, SQLModel, create_engine

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres_password@db:5432/ecu_config")
engine = create_engine(DATABASE_URL, echo=True)

def init_db():
    logger = logging.getLogger("ecu_backend")
    try:
        with engine.connect() as conn:
            try:
                conn.execute(text("SELECT payload FROM customcommand LIMIT 1"))
            except Exception:
                conn.rollback()
                logger.info("Outdated 'customcommand' table detected. Re-initializing schema...")
                conn.execute(text("DROP TABLE IF EXISTS customcommand CASCADE"))
                conn.commit()

            try:
                conn.execute(text("SELECT port FROM ecustatus LIMIT 1"))
            except Exception:
                conn.rollback()
                logger.info("Outdated 'ecustatus' table detected. Re-initializing schema...")
                conn.execute(text("DROP TABLE IF EXISTS ecustatus CASCADE"))
                conn.commit()
    except Exception as e:
        logger.warning(f"Database schema pre-check skipped: {e!s}")

    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
