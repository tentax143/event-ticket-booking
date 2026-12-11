"""Authentication endpoints: registration."""

from fastapi import APIRouter, status

from app.api.deps import AuthServiceDep
from app.models import User
from app.schemas.auth import RegisterRequest, UserResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
def register(payload: RegisterRequest, auth_service: AuthServiceDep) -> User:
    """Create a normal (non-admin) user account."""
    return auth_service.register(name=payload.name, email=payload.email, password=payload.password)
