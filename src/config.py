"""Application configuration."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Application
    app_name: str = "Market Hub"
    debug: bool = False

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/markethub.db"

    # Browser automation
    headless: bool = True
    slow_mo: int = 0  # Milliseconds between actions (for debugging)

    # Platform URLs (adjust for your country)
    vinted_base_url: str = "https://www.vinted.es"
    wallapop_base_url: str = "https://es.wallapop.com"

    # Session storage
    sessions_dir: Path = Path("sessions")

    # Rate limiting (human-like delays)
    min_delay: float = 0.5  # seconds
    max_delay: float = 2.0  # seconds


settings = Settings()

# Ensure directories exist
settings.sessions_dir.mkdir(exist_ok=True)
Path("data").mkdir(exist_ok=True)
