"""Application settings — environment and YAML driven."""

from functools import lru_cache
from pathlib import Path
from typing import List

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development", alias="APP_ENV")
    app_name: str = Field(default="Claude Assistant Bot", alias="APP_NAME")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")

    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/app.db",
        alias="DATABASE_URL",
    )

    jwt_secret: str = Field(default="dev-secret-change-in-production", alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_expire_minutes: int = Field(default=1440, alias="JWT_EXPIRE_MINUTES")

    fernet_key: str = Field(default="", alias="FERNET_KEY")
    claude_cli_path: str = Field(default="claude", alias="CLAUDE_CLI_PATH")
    workspace_root: str = Field(default="../workspace", alias="WORKSPACE_ROOT")
    uploads_dir: str = Field(default="../workspace/uploads", alias="UPLOADS_DIR")
    cors_origins: str = Field(
        default="http://localhost:5173",
        alias="CORS_ORIGINS",
    )

    setup_complete: bool = Field(default=False, alias="SETUP_COMPLETE")
    rate_limit_per_minute: int = Field(default=60, alias="RATE_LIMIT_PER_MINUTE")
    max_context_history_messages: int = Field(default=20, alias="MAX_CONTEXT_HISTORY_MESSAGES")
    max_upload_mb: int = Field(default=10, alias="MAX_UPLOAD_MB")
    claude_timeout_seconds: int = Field(default=300, alias="CLAUDE_TIMEOUT_SECONDS")

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def workspace_path(self) -> Path:
        return Path(self.workspace_root).resolve()

    @property
    def uploads_path(self) -> Path:
        return Path(self.uploads_dir).resolve()


def load_yaml_config(path: Path | None = None) -> dict:
    if path is None:
        path = Path(__file__).resolve().parents[3] / "config" / "config.yaml"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


@lru_cache
def get_settings() -> Settings:
    return Settings()
