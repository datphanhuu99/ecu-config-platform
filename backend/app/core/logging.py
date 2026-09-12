import logging
import os


def setup_logging() -> None:
    """Configure the root logger once at app startup."""
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-8s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # SQLAlchemy engine logs every statement at INFO when echo=True, drown it.
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
