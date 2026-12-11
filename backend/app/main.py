"""FastAPI application factory.

Run with ``uvicorn app.main:create_app --factory``: settings are read when the app is built,
so importing this module never requires secrets such as ``JWT_SECRET``.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pwdlib import PasswordHash

from app.api.errors import register_exception_handlers
from app.api.routes import auth, bookings, events, health
from app.core.clock import Clock, SystemClock
from app.core.config import Settings
from app.core.security import default_password_hasher
from app.db.session import create_db_engine, create_session_factory


def create_app(
    settings: Settings | None = None,
    password_hasher: PasswordHash | None = None,
    clock: Clock | None = None,
) -> FastAPI:
    """Build the API.

    Tests pass their own settings (such as a temporary database), a cheap password hasher and a
    fixed clock; production uses the default Argon2 parameters and the system clock.
    """
    settings = settings or Settings()
    engine = create_db_engine(settings.database_url)

    app = FastAPI(title="Event Ticket Booking API", version="0.1.0")
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.password_hasher = password_hasher or default_password_hasher()
    app.state.clock = clock or SystemClock()
    if settings.cors_origins:
        # Only the listed origins, never a wildcard. The token travels in the Authorization
        # header, not in a cookie, so credentials (cookies) stay disallowed.
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
        )
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(events.router)
    app.include_router(bookings.router)
    return app
