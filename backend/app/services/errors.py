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


class InvalidInputError(DomainError):
    """A value is invalid in a way only the service can tell (for example, against the clock).

    It is reported exactly like a schema validation error: 400 VALIDATION_ERROR with the field.
    """

    code = "VALIDATION_ERROR"

    def __init__(self, field: str, message: str) -> None:
        super().__init__(message)
        self.field = field


class AuthenticationError(DomainError):
    """The caller could not be identified: bad credentials or a missing/invalid token."""


class InvalidCredentialsError(AuthenticationError):
    """AUTH-07: wrong password or unknown email; deliberately does not say which."""

    code = "INVALID_CREDENTIALS"

    def __init__(self) -> None:
        super().__init__("Incorrect email or password.")


class NotAuthenticatedError(AuthenticationError):
    """AUTH-09: the bearer token is missing, malformed, wrongly signed or expired."""

    code = "NOT_AUTHENTICATED"

    def __init__(self) -> None:
        super().__init__("Missing or invalid access token.")


class PermissionDeniedError(DomainError):
    """The caller is identified but not allowed to do this."""


class AdminRequiredError(PermissionDeniedError):
    """ROLE-01: the endpoint is for admins only."""

    code = "ADMIN_REQUIRED"

    def __init__(self) -> None:
        super().__init__("Only administrators can do this.")


class NotBookingOwnerError(PermissionDeniedError):
    """CAN-02: only the user who made a booking may cancel it (admins included, PLAN §8.11)."""

    code = "NOT_BOOKING_OWNER"

    def __init__(self) -> None:
        super().__init__("Only the person who made this booking can cancel it.")


class NotFoundError(DomainError):
    """The resource the request names does not exist."""


class EventNotFoundError(NotFoundError):
    """UPD-05, DEL-03: no event has this id (it never existed or was deleted)."""

    code = "EVENT_NOT_FOUND"

    def __init__(self) -> None:
        super().__init__("No event has this id.")


class BookingNotFoundError(NotFoundError):
    """CAN-05: no booking has this id."""

    code = "BOOKING_NOT_FOUND"

    def __init__(self) -> None:
        super().__init__("No booking has this id.")


class ConflictError(DomainError):
    """The request is valid but conflicts with the current state of a resource."""


class EmailTakenError(ConflictError):
    """AUTH-02: an account with this email already exists."""

    code = "EMAIL_TAKEN"

    def __init__(self) -> None:
        super().__init__("An account with this email already exists.")


class EventCodeTakenError(ConflictError):
    """EVT-02: another event already uses this code (compared case-insensitively)."""

    code = "EVENT_CODE_TAKEN"

    def __init__(self) -> None:
        super().__init__("Another event already uses this code.")


class EventAlreadyStartedError(ConflictError):
    """BK-07: the event has started (now >= starts_at), so its bookings can no longer change."""

    code = "EVENT_ALREADY_STARTED"

    def __init__(self) -> None:
        super().__init__("This event has already started.")


class EventHasBookingsError(ConflictError):
    """DEL-02: the event has bookings (confirmed or cancelled), so it is kept with them."""

    code = "EVENT_HAS_BOOKINGS"

    def __init__(self) -> None:
        super().__init__("This event has bookings, so it cannot be deleted.")


class BookingAlreadyCancelledError(ConflictError):
    """CAN-03: the booking was cancelled before, so its seats were already given back."""

    code = "BOOKING_ALREADY_CANCELLED"

    def __init__(self) -> None:
        super().__init__("This booking is already cancelled.")


class InsufficientSeatsError(ConflictError):
    """BK-02, BK-03: the event has fewer seats left than the booking asks for."""

    code = "INSUFFICIENT_SEATS"

    def __init__(self) -> None:
        super().__init__("Not enough seats are left for this booking.")


class EmailBelongsToUserError(ConflictError):
    """ROLE-03: the admin email belongs to a normal user, who is never promoted."""

    code = "EMAIL_BELONGS_TO_USER"

    def __init__(self, email: str) -> None:
        super().__init__(
            f"{email} belongs to an existing normal user, and create-admin never promotes accounts."
        )
