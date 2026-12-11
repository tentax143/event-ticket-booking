"""Event endpoints."""

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.api.deps import require_admin

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", dependencies=[Depends(require_admin)])
def create_event() -> JSONResponse:
    """Placeholder until EVT-01 (Slice 4): answers 501 so it cannot be mistaken for success."""
    return JSONResponse(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        content={"code": "NOT_IMPLEMENTED", "detail": "Creating events is not available yet."},
    )
