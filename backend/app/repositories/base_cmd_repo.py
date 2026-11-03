from typing import Any, Generic, List, Optional, TypeVar
from uuid import UUID
from sqlmodel import Session, select

ModelT = TypeVar("ModelT")


class BaseCmdRepo(Generic[ModelT]):
    """
    Generic repository for command entities with nested eager-loaded trees.
    Subclasses declare `model` and override `_full_load_options()`.
    """

    model: type[Any]

    @classmethod
    def get_commands(cls, db: Session, offset: int = 0, limit: int = 100) -> List[ModelT]:
        """Retrieve a paginated summary list of commands."""
        statement = (
            select(cls.model)
            .order_by(cls.model.opcode, cls.model.id)
            .offset(offset)
            .limit(limit)
        )
        return db.exec(statement).all()

    @classmethod
    def get_raw_tags(cls, db: Session) -> List[str]:
        """Every non-empty `tags` value on this model, for the shared tag-suggestion pool."""
        statement = select(cls.model.tags).where(cls.model.tags.is_not(None))
        return [t for t in db.exec(statement).all() if t]

    @classmethod
    def add_commands(cls, db: Session, commands: List[ModelT]) -> None:
        """Stage commands (with their nested tree) without committing."""
        db.add_all(commands)

    @classmethod
    def get_full_commands(cls, db: Session) -> List[ModelT]:
        """Retrieve all commands with their full nested structure."""
        statement = select(cls.model).options(*cls._full_load_options())
        return db.exec(statement).all()

    @classmethod
    def get_command_by_id(cls, db: Session, id: UUID) -> Optional[ModelT]:
        """Retrieve a specific command by ID with its full nested structure via eager loading."""
        statement = (
            select(cls.model)
            .where(cls.model.id == id)
            .options(*cls._full_load_options())
        )
        return db.exec(statement).first()

    @classmethod
    def get_full_commands_by_ids(cls, db: Session, ids: List[UUID]) -> List[ModelT]:
        """Retrieve multiple commands by ID with their full nested structure."""
        if not ids:
            return []
        statement = (
            select(cls.model)
            .where(cls.model.id.in_(ids))
            .options(*cls._full_load_options())
        )
        return db.exec(statement).all()

    @classmethod
    def save(cls, db: Session, command: ModelT) -> None:
        """Persist a new or modified command tree in one commit."""
        db.add(command)
        db.commit()

    @classmethod
    def delete_many(cls, db: Session, ids: List[UUID]) -> List[UUID]:
        """
        Delete every command in `ids` in one commit, or none of them.
        Returns the ids that were not found; when that list is not empty nothing is deleted.
        """
        commands = db.exec(select(cls.model).where(cls.model.id.in_(ids))).all()
        missing = sorted(set(ids) - {c.id for c in commands}, key=str)
        if missing:
            return missing
        for command in commands:
            db.delete(command)
        db.commit()
        return []

    @classmethod
    def delete(cls, db: Session, id: UUID) -> bool:
        """Delete a single command by ID; cascades to all nested children."""
        db_command = db.get(cls.model, id)
        if not db_command:
            return False
        db.delete(db_command)
        db.commit()
        return True

    @classmethod
    def _full_load_options(cls) -> tuple[Any, ...]:
        raise NotImplementedError
