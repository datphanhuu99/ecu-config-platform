from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models.domain import ConsoleLog, EcuStatus


def create_console_log(session: Session, direction: str, command_id: int, raw_bytes: bytes, parsed_data: str | None = None) -> ConsoleLog:
    log_entry = ConsoleLog(
        direction=direction,
        command_id=command_id,
        raw_bytes=raw_bytes.hex(),
        parsed_data=parsed_data
    )
    session.add(log_entry)
    session.commit()
    session.refresh(log_entry)
    return log_entry

def get_console_logs(session: Session, limit: int = 100) -> list[ConsoleLog]:
    statement = select(ConsoleLog).order_by(ConsoleLog.id.desc()).limit(limit)
    return session.exec(statement).all()

def get_ecu_status(session: Session) -> EcuStatus:
    statement = select(EcuStatus).limit(1)
    status = session.exec(statement).first()
    if not status:
        status = EcuStatus()
        session.add(status)
        session.commit()
        session.refresh(status)
    return status

def update_ecu_status(session: Session, connected: bool = None, port: str = None, baudrate: int = None, increment_error: bool = False) -> EcuStatus:
    status = get_ecu_status(session)
    if connected is not None:
        status.connected = connected
    if port is not None:
        status.port = port
    if baudrate is not None:
        status.baudrate = baudrate
    if increment_error:
        status.error_count += 1
    
    status.last_updated = datetime.now(timezone.utc)
    session.add(status)
    session.commit()
    session.refresh(status)
    return status
