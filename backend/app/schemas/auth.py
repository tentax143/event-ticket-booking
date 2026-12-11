"""Request and response bodies for the auth endpoints."""

from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.schemas.text import NoNul


def normalise_email(email: str) -> str:
    """AUTH-02/AUTH-06: one account per address, whatever its letter case or surrounding spaces.

    Used for both registration and login. EmailStr only lower-cases the domain, so the whole
    address is lower-cased here.
    """
    return email.strip().lower()


# AUTH-03: a non-blank name of at most 100 characters (surrounding spaces are trimmed).
PersonName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100), NoNul
]
# AUTH-03: passwords are kept exactly as typed (spaces included), 8 to 128 characters.
Password = Annotated[str, Field(min_length=8, max_length=128)]


class RegisterRequest(BaseModel):
    """Body of POST /api/auth/register."""

    # AUTH-04: unknown fields such as "role" are an error, so nobody can sign up as an admin.
    model_config = ConfigDict(extra="forbid")

    name: PersonName
    email: Annotated[EmailStr, AfterValidator(normalise_email)]
    password: Password


class LoginRequest(BaseModel):
    """Body of POST /api/auth/login."""

    email: Annotated[str, AfterValidator(normalise_email)]
    password: str


class UserResponse(BaseModel):
    """The public view of a user: never includes the password or its hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str


class TokenResponse(BaseModel):
    """A bearer access token and the user it belongs to."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
