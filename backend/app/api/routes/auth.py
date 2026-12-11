"""Authentication endpoints: registration."""

from fastapi import APIRouter, status
from sqlalchemy import select

from app.api.deps import SessionDep
from app.core.security import hash_password
from app.models import User
from app.schemas.auth import RegisterRequest, UserResponse
from app.services.errors import EmailTakenError

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
def register(payload: RegisterRequest, session: SessionDep) -> User:
    """Create a normal (non-admin) user account."""
    if session.scalar(select(User).where(User.email == payload.email)) is not None:
        raise EmailTakenError()
    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="user",
    )
    session.add(user)
    session.commit()
    return user
