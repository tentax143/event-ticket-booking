"""FastAPI application factory.

Run with ``uvicorn app.main:create_app --factory``: settings are read when the app is built,
so importing this module never requires secrets such as ``JWT_SECRET``.
"""

from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.routes import auth, events, health
from app.core.config import Settings
from app.db.session import create_db_engine, create_session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API. Tests pass their own settings, such as a temporary database."""
    settings = settings or Settings()
    engine = create_db_engine(settings.database_url)

    app = FastAPI(title="Event Ticket Booking API", version="0.1.0")
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(events.router)
    return app
