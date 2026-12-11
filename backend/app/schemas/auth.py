"""Request and response bodies for the auth endpoints."""

from pydantic import BaseModel, ConfigDict, field_validator


class RegisterRequest(BaseModel):
    """Body of POST /api/auth/register."""

    name: str
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalise_email(cls, email: str) -> str:
        """AUTH-02: one account per address, whatever its letter case or surrounding spaces."""
        return email.strip().lower()


class UserResponse(BaseModel):
    """The public view of a user: never includes the password or its hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
