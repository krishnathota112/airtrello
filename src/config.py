"""Configuration management using pydantic-settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Airtable Configuration
    airtable_api_key: str
    airtable_base_id: str
    airtable_table_name: str = "Leads"
    
    # Trello Configuration
    trello_api_key: str
    trello_token: str
    trello_board_id: str
    
    # Trello List IDs for status mapping
    trello_list_todo: str
    trello_list_in_progress: str
    trello_list_done: str
    trello_list_lost: str
    
    # Logging
    log_level: str = "INFO"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )


# Global settings instance
settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create settings instance."""
    global settings
    if settings is None:
        settings = Settings()
    return settings
