from sqlmodel import Session, create_engine

from app import models  # noqa: F401 - import side effect registers all tables on SQLModel.metadata
from app.core.config import settings

engine = create_engine(
    settings.database_url,
    echo=settings.sql_echo,
    pool_pre_ping=True,
)


def get_session():
    with Session(engine) as session:
        yield session
