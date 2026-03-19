from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./media/app.db"
    media_root: Path = Path("./media")
    static_root: Path = Path("./static")

    api_key: str | None = None
    allow_origins: list[str] = ["*"]
    seed_demo: bool = True  # set via SEED_DEMO=true/false


settings = Settings()
