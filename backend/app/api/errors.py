"""Exception handlers that turn failures into the shared error envelope (PLAN §5.5).

Every error body has the shape ``{"code": ..., "detail": ..., "errors": [...]}``; ``errors``
lists ``{"field", "message"}`` pairs and is only present for validation failures.
"""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.services.errors import (
    AuthenticationError,
    ConflictError,
    DomainError,
    InvalidInputError,
    NotFoundError,
    PermissionDeniedError,
)

# Pydantic error locations start with where the value came from, e.g. ("body", "email").
_REQUEST_PARTS = {"body", "query", "path", "header", "cookie"}

# Codes for the errors the framework raises itself (unknown route, wrong method).
_CODE_BY_FRAMEWORK_STATUS = {
    status.HTTP_404_NOT_FOUND: "NOT_FOUND",
    status.HTTP_405_METHOD_NOT_ALLOWED: "METHOD_NOT_ALLOWED",
}

# Which HTTP status each kind of domain error becomes. Subclasses inherit their parent's status,
# so a new rule only needs a new error class, not a new handler.
_STATUS_BY_ERROR_KIND: dict[type[DomainError], int] = {
    InvalidInputError: status.HTTP_400_BAD_REQUEST,
    AuthenticationError: status.HTTP_401_UNAUTHORIZED,
    PermissionDeniedError: status.HTTP_403_FORBIDDEN,
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
}


def register_exception_handlers(app: FastAPI) -> None:
    """Install the handlers on ``app``."""
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(DomainError, _handle_domain_error)
    app.add_exception_handler(StarletteHTTPException, _handle_framework_error)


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


def _handle_domain_error(_request: Request, exc: DomainError) -> JSONResponse:
    """A refused business rule becomes its mapped status with the error's code and message.

    Every 401 carries ``WWW-Authenticate: Bearer`` (AUTH-09), as HTTP requires for that status.
    An InvalidInputError has the same shape as a schema validation error, ``errors`` included.
    """
    status_code = _status_for(exc)
    headers = (
        {"WWW-Authenticate": "Bearer"} if status_code == status.HTTP_401_UNAUTHORIZED else None
    )
    content: dict[str, object] = {"code": exc.code, "detail": exc.message}
    if isinstance(exc, InvalidInputError):
        content["detail"] = f"{exc.field}: {exc.message}"
        content["errors"] = [{"field": exc.field, "message": exc.message}]
    return JSONResponse(status_code=status_code, content=content, headers=headers)


def _handle_framework_error(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """ERR-01: routing errors use the envelope too, keeping headers such as ``Allow``."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": _CODE_BY_FRAMEWORK_STATUS.get(exc.status_code, "HTTP_ERROR"),
            "detail": exc.detail,
        },
        headers=exc.headers,
    )


def _status_for(exc: DomainError) -> int:
    """The status of the closest mapped ancestor of the error's class."""
    for kind in type(exc).__mro__:
        if kind in _STATUS_BY_ERROR_KIND:
            return _STATUS_BY_ERROR_KIND[kind]
    raise TypeError(f"No HTTP status mapped for {type(exc).__name__}") from exc


def _field_name(location: tuple) -> str:
    """Dotted field path without the leading request part, e.g. ("body", "email") -> "email"."""
    parts = list(location)
    if parts and parts[0] in _REQUEST_PARTS and len(parts) > 1:
        parts = parts[1:]
    return ".".join(str(part) for part in parts)
