"""Domain errors raised when a business rule refuses a request.

They carry a machine-readable ``code`` and a human-readable ``message`` and know nothing about
HTTP; ``app.api.errors`` decides which status each kind of error becomes (PLAN §5.1).
"""


class DomainError(Exception):
    """Base class: a business rule refused the request."""

    code = "DOMAIN_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ConflictError(DomainError):
    """The request is valid but conflicts with the current state of a resource."""


class EmailTakenError(ConflictError):
    """AUTH-02: an account with this email already exists."""

    code = "EMAIL_TAKEN"

    def __init__(self) -> None:
        super().__init__("An account with this email already exists.")
