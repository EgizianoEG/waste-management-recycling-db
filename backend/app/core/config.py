"""Application settings loaded via pydantic-settings from backend/.env."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ENV_FILE = BACKEND_DIR / ".env"
DEFAULT_REPORTS_SQL_DIR = REPO_ROOT / "database" / "06_reports_dql"


class Settings(BaseSettings):
    """Fail-fast configuration for local SQL Server and Azure SQL deployments."""

    model_config = SettingsConfigDict(
        env_file=str(DEFAULT_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["development", "production"] = "development"
    app_log_level: str = "INFO"

    db_server: str = Field(..., min_length=1)
    db_name: str = Field(..., min_length=1)
    db_trusted_connection: bool = False
    db_user: str = ""
    db_password: str = ""
    db_driver: str = ""
    db_encrypt: bool = True
    db_trust_server_cert: bool = True

    jwt_secret_key: str = Field(..., min_length=16)
    jwt_expire_minutes: int = Field(default=480, ge=5, le=10080)

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    reports_sql_dir: str = ""

    @model_validator(mode="after")
    def validate_db_credentials(self) -> Settings:
        if not self.db_trusted_connection:
            if not self.db_user.strip() or not self.db_password:
                raise ValueError(
                    "DB_USER and DB_PASSWORD are required when DB_TRUSTED_CONNECTION is false."
                )
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_reports_sql_dir(self) -> Path:
        if self.reports_sql_dir.strip():
            return Path(self.reports_sql_dir.strip()).expanduser().resolve()
        return DEFAULT_REPORTS_SQL_DIR


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
