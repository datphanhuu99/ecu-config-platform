import logging

from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine

from app import models  # noqa: F401 - import side effect registers all tables on SQLModel.metadata
from app.core.config import get_settings

settings = get_settings()
engine = create_engine(settings.database_url, echo=settings.sql_echo)


def _add_missing_columns(logger: logging.Logger) -> None:
    """There's no migration tool here — create_all() only adds new tables,
    it never alters existing ones. So a DB created before a column existed
    (e.g. `tags` on tx_command/rx_command) is missing it forever unless we
    patch it in here. Additive only: a nullable column, no data touched."""
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table, column, ddl_type in (
            ("tx_command", "tags", "VARCHAR"),
            ("rx_command", "tags", "VARCHAR"),
        ):
            if table not in inspector.get_table_names():
                continue
            existing_columns = {col["name"] for col in inspector.get_columns(table)}
            if column in existing_columns:
                continue
            logger.info("Adding missing column %s.%s", table, column)
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_type}"))


def init_db():
    logger = logging.getLogger(__name__)
    logger.info("Initializing database schema...")
    try:
        SQLModel.metadata.create_all(engine)
        _add_missing_columns(logger)
    except Exception:
        logger.exception("Database initialization failed")
        raise
    logger.info("Database schema initialized successfully.")

def get_session():
    with Session(engine) as session:
        yield session
