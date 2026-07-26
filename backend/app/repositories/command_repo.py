
from sqlmodel import Session, select

from app.models.domain import CustomCommand, CustomCommandCreate


def create_custom_command(session: Session, command: CustomCommandCreate) -> CustomCommand:
    db_command = CustomCommand.from_orm(command)
    session.add(db_command)
    session.commit()
    session.refresh(db_command)
    return db_command

def get_custom_commands(session: Session, skip: int = 0, limit: int = 100) -> list[CustomCommand]:
    statement = select(CustomCommand).offset(skip).limit(limit).order_by(CustomCommand.id.desc())
    return session.exec(statement).all()

def get_custom_command(session: Session, command_id: int) -> CustomCommand | None:
    return session.get(CustomCommand, command_id)

def delete_custom_command(session: Session, db_command: CustomCommand) -> None:
    session.delete(db_command)
    session.commit()

def update_custom_command(session: Session, db_command: CustomCommand, update_data: dict) -> CustomCommand:
    for key, value in update_data.items():
        setattr(db_command, key, value)
    session.add(db_command)
    session.commit()
    session.refresh(db_command)
    return db_command
