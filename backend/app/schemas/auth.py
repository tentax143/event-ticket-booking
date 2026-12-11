"""Request and response bodies for the auth endpoints."""

from pydantic import BaseModel, ConfigDict


class RegisterRequest(BaseModel):
    """Body of POST /api/auth/register."""

    name: str
    email: str
    password: str


class UserResponse(BaseModel):
    """The public view of a user: never includes the password or its hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
