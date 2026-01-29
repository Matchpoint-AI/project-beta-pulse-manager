"""Configuration for pulse-manager service using Pydantic Settings."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Service configuration from environment variables."""

    # GCP Project
    GOOGLE_CLOUD_PROJECT: str = ""

    # Pub/Sub Topics
    USER_PULSES_TOPIC: str = "user-pulses"

    # Service settings
    PORT: int = 8080
    LOG_LEVEL: str = "INFO"

    class Config:
        """Pydantic config."""

        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
