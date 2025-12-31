"""Application configuration and settings."""

from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # App
    app_name: str = "Wheel Tracker"
    debug: bool = True
    
    # Database
    database_url: str = "postgresql+asyncpg://wheeltracker:localdevpassword@localhost:5432/wheeltracker"
    database_url_sync: str = "postgresql://wheeltracker:localdevpassword@localhost:5432/wheeltracker"
    
    # Schwab OAuth
    schwab_client_id: Optional[str] = None
    schwab_client_secret: Optional[str] = None
    schwab_redirect_uri: str = "http://127.0.0.1:8000/api/connectors/schwab/callback"
    
    # Security
    encryption_key: str = "dev-key-change-in-production-32ch"  # 32 chars for Fernet
    
    # Sync settings
    sync_interval_minutes: int = 15
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance."""
    return Settings()