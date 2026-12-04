from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Centralised backend configuration.

    All env-var access must go through get_settings() so defaults, parsing
    and validation live in one place. extra="ignore" so docker-compose vars
    like POSTGRES_USER do not raise when the same .env is shared.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Database ---
    database_url: str = "postgresql://postgres:postgres_password@localhost:5432/ecu_configurator"
    sql_echo: bool = False

    # --- Logging ---
    log_level: str = "INFO"

    # --- CORS ---
    # Only browser clients are affected; non-browser callers (curl, Postman) bypass CORS.
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    # --- Upload / sync limits ---
    max_upload_bytes: int = 5 * 1024 * 1024
    max_uncompressed_bytes: int = 50 * 1024 * 1024

    # --- ECU transport / streaming ---
    rx_queue_maxsize: int = 1000
    rx_read_timeout_s: float = 0.1
    rx_max_frame_bytes: int = 8192
    log_buffer_max_entries: int = 200
    ws_send_timeout_s: float = 1.0
    ecu_session_cookie_name: str = "ecu_session"
    ecu_session_idle_ttl_s: float = 1800.0
    ecu_ws_disconnect_grace_s: float = 60.0

    # --- ECU traffic file logging ---
    traffic_log_enabled: bool = True
    traffic_log_path: str = "logs/ecu_traffic.log"
    traffic_log_max_bytes: int = 10 * 1024 * 1024
    traffic_log_backup_count: int = 19


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
