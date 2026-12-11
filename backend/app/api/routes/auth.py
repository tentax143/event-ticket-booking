"""Authentication endpoints: registration."""

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy import select

from app.api.deps import SessionDep
from app.core.security import hash_password
from app.models import User
from app.schemas.auth import RegisterRequest, UserResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
def register(payload: RegisterRequest, session: SessionDep) -> User | JSONResponse:
    """Create a normal (non-admin) user account."""
    if session.scalar(select(User).where(User.email == payload.email)) is not None:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"code": "EMAIL_TAKEN", "detail": "An account with this email already exists."},
        )
    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="user",
    )
    session.add(user)
    session.commit()
    return user
