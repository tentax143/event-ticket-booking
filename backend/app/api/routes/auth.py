"""Authentication endpoints: registration."""

from fastapi import APIRouter, status

from app.api.deps import SessionDep
from app.models import User
from app.schemas.auth import RegisterRequest, UserResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
def register(payload: RegisterRequest, session: SessionDep) -> User:
    """Create a normal (non-admin) user account."""
    user = User(name=payload.name, email=payload.email, role="user")
    session.add(user)
    session.commit()
    return user
