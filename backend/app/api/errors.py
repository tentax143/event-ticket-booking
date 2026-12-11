"""Exception handlers that turn failures into the shared error envelope (PLAN §5.5).

Every error body has the shape ``{"code": ..., "detail": ..., "errors": [...]}``; ``errors``
lists ``{"field", "message"}`` pairs and is only present for validation failures.
"""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

# Pydantic error locations start with where the value came from, e.g. ("body", "email").
_REQUEST_PARTS = {"body", "query", "path", "header", "cookie"}


def register_exception_handlers(app: FastAPI) -> None:
    """Install the handlers on ``app``."""
    app.add_exception_handler(RequestValidationError, _handle_validation_error)


def _handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """ERR-01: invalid input is a 400 (not FastAPI's default 422) with field-level errors."""
    errors = [
        {"field": _field_name(error["loc"]), "message": error["msg"]} for error in exc.errors()
    ]
    detail = "; ".join(f"{error['field']}: {error['message']}" for error in errors)
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"code": "VALIDATION_ERROR", "detail": detail, "errors": errors},
    )


def _field_name(location: tuple) -> str:
    """Dotted field path without the leading request part, e.g. ("body", "email") -> "email"."""
    parts = list(location)
    if parts and parts[0] in _REQUEST_PARTS and len(parts) > 1:
        parts = parts[1:]
    return ".".join(str(part) for part in parts)
