from pathlib import Path
import pytest

from app.loggers import traffic_file_logger


@pytest.fixture(autouse=True)
def isolate_traffic_log_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """
    Prevent TestClient(app) lifespan in integration tests from creating or
    polluting the real logs/ecu_traffic.log in the workspace.
    """
    monkeypatch.setattr(traffic_file_logger, "_log_path", tmp_path / "ecu_traffic.log")
    yield
    traffic_file_logger.stop()
