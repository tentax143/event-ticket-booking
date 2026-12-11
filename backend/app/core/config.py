"""Application settings, read from environment variables or a local ``.env`` file."""

from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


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
    # Web origins allowed to call the API from another origin, e.g. "https://app.example.com".
    # Empty by default: the deployed frontend shares the API's origin, so it needs no CORS.
    cors_origins: Annotated[list[str], NoDecode] = []

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        """CORS_ORIGINS is a comma-separated list; blanks around each origin are ignored."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value
