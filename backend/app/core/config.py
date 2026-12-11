"""Application settings, read from environment variables or a local ``.env`` file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Every field can be overridden by an environment variable."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # A real database file, as the brief requires (in-memory databases are not enough).
    database_url: str = "sqlite:///./event_booking.db"
