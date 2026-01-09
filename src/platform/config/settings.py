"""
Application Settings

Centralized configuration using Pydantic Settings.
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""
    
    # Database
    database_url: str = "sqlite:///workspace.db"
    
    # Google OAuth
    google_oauth_client_id: str
    google_oauth_client_secret: str
    workspace_external_url: str
    
    # Encryption
    encryption_key: str
    
    # Server
    port: int = 8000
    debug: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get singleton settings instance"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
