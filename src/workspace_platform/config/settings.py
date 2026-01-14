"""
Application Settings

Centralized configuration using Pydantic Settings.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""
    
    # Database (required - set via DATABASE_URL env var)
    database_url: str
    
    # Google OAuth
    google_oauth_client_id: str
    google_oauth_client_secret: str
    workspace_external_url: str
    
    # Encryption
    encryption_key: str
    
    # Server
    port: int = 8000
    debug: bool = False
    
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore"  # Ignore extra fields from .env
    )


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get singleton settings instance"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
