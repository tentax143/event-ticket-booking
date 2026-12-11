"""Application settings, read from environment variables or a local ``.env`` file."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Just the database location: all that migrations need (no secrets required)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # A real database file, as the brief requires (in-memory databases are not enough).
    database_url: str = "sqlite:///./event_booking.db"


class Settings(DatabaseSettings):
    """Full runtime configuration of the API. Every field can be set by an environment variable."""

    # Signs access tokens. Required, with no default, so a deployment can never run on a
    # well-known secret; 32+ characters because shorter HMAC keys are brute-forceable.
    jwt_secret: str = Field(min_length=32)
    access_token_expire_minutes: int = 60
