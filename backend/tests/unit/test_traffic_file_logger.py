import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import Settings
from app.ecu_communication.streaming.log_buffer import LogBuffer, LogEntry
from app.loggers import TrafficFileLogger, format_traffic_entry


def _make_entry(
    direction: str = "RX",
    success: bool = True,
    command: str = "SpeedReport (0x55)",
    raw_frame_hex: str = "02550403E8A1B200",
    raw_cmd_hex: str = "5503E8",
    data: dict | None = None,
    message: str | None = None,
) -> LogEntry:
    return LogEntry(
        id=uuid.UUID("12345678-1234-5678-1234-567812345678"),
        direction=direction,  # type: ignore[arg-type]
        raw_frame_hex=raw_frame_hex,
        parsed_data={
            "success": success,
            "command": command,
            "data": {"RPM": 1000} if data is None and success else data,
            "message": message,
            "raw_cmd_hex": raw_cmd_hex,
        },
        timestamp=datetime(2026, 10, 30, 16, 35, 0, tzinfo=timezone.utc),
    )


def test_default_settings_for_traffic_log():
    settings = Settings()
    assert settings.traffic_log_enabled is True
    assert settings.traffic_log_path == "logs/ecu_traffic.log"
    assert settings.traffic_log_max_bytes == 10 * 1024 * 1024
    assert settings.traffic_log_backup_count == 19


def test_format_traffic_entry_uses_utc_and_pipe_delimiter():
    entry = _make_entry(direction="RX", success=True)
    line = format_traffic_entry(entry)

    assert line == (
        '2026-10-30T16:35:00+00:00 | RX | OK  | cmd="SpeedReport (0x55)" | '
        'frame=02550403E8A1B200 | raw_cmd=5503E8 | data={"RPM": 1000} | '
        "msg=null | id=12345678-1234-5678-1234-567812345678"
    )


def test_format_traffic_entry_marks_failed_rx_as_err():
    entry = _make_entry(
        direction="RX",
        success=False,
        command="Unknown (0x10)",
        raw_frame_hex="021002FF0000",
        raw_cmd_hex="10FF",
        data=None,
        message="CRC16 checksum mismatch. Packet may be corrupted.",
    )
    line = format_traffic_entry(entry)
    assert " | RX | ERR | " in line
    assert 'msg="CRC16 checksum mismatch. Packet may be corrupted."' in line


def test_traffic_file_logger_creates_directory_and_writes_entries(tmp_path: Path):
    log_file = tmp_path / "nested" / "logs" / "ecu_traffic.log"
    file_logger = TrafficFileLogger(log_path=str(log_file), enabled=True)
    assert file_logger.start() is True
    assert file_logger.is_active is True
    try:
        file_logger.on_entry(_make_entry(direction="TX", command="SetSpeed (0x20)"))
        file_logger.on_entry(_make_entry(direction="RX", command="SpeedReport (0x55)"))
    finally:
        file_logger.stop()

    assert file_logger.is_active is False
    assert log_file.exists()
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert " | TX | OK  | " in lines[0]
    assert " | RX | OK  | " in lines[1]


def test_traffic_file_logger_rotates_and_caps_total_files(tmp_path: Path):
    log_file = tmp_path / "logs" / "ecu_traffic.log"
    # Small max_bytes so rotation triggers after every few entries; backup_count=2
    # means 1 active file + 2 rotated files = 3 total files max.
    file_logger = TrafficFileLogger(
        log_path=str(log_file),
        max_bytes=250,
        backup_count=2,
        enabled=True,
    )
    assert file_logger.start() is True
    try:
        for i in range(15):
            file_logger.on_entry(_make_entry(raw_frame_hex=f"AA{i:04X}00"))
    finally:
        file_logger.stop()

    created_files = sorted(p.name for p in log_file.parent.iterdir())
    assert created_files == [
        "ecu_traffic.log",
        "ecu_traffic.log.1",
        "ecu_traffic.log.2",
    ]


def test_traffic_file_logger_disabled_does_not_create_file(tmp_path: Path):
    log_file = tmp_path / "logs" / "ecu_traffic.log"
    file_logger = TrafficFileLogger(log_path=str(log_file), enabled=False)
    assert file_logger.start() is False
    assert file_logger.is_active is False
    file_logger.on_entry(_make_entry())
    file_logger.stop()

    assert not log_file.exists()


def test_traffic_file_logger_drops_when_queue_full(tmp_path: Path):
    log_file = tmp_path / "logs" / "ecu_traffic.log"
    file_logger = TrafficFileLogger(
        log_path=str(log_file),
        enabled=True,
        queue_maxsize=1,
    )
    # Attach a pre-filled queue without starting the consumer thread to deterministically trigger Full.
    import queue

    full_queue: "queue.Queue" = queue.Queue(maxsize=1)
    full_queue.put_nowait("occupied")
    file_logger._queue = full_queue  # type: ignore[assignment]

    file_logger.on_entry(_make_entry())
    assert file_logger.dropped_count == 1


def test_traffic_file_logger_integration_with_log_buffer(tmp_path: Path):
    log_file = tmp_path / "ecu_traffic.log"
    file_logger = TrafficFileLogger(log_path=str(log_file), enabled=True)
    buf = LogBuffer(max_entries=10)

    assert file_logger.start() is True
    buf.subscribe(file_logger.on_entry)
    try:
        entry = buf.append(
            direction="TX",
            raw_frame_hex="02200403E8C3D400",
            parsed_data={
                "success": True,
                "command": "SetSpeed (0x20)",
                "data": {"target_rpm": 1000},
                "message": "Command sent successfully",
                "raw_cmd_hex": "2003E8",
            },
        )
    finally:
        buf.unsubscribe(file_logger.on_entry)
        file_logger.stop()

    content = log_file.read_text(encoding="utf-8")
    assert str(entry.id) in content
    assert 'cmd="SetSpeed (0x20)"' in content
