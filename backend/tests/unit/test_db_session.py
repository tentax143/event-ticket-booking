"""Database connection settings the business rules rely on."""

import pytest
from fastapi import FastAPI


def test_sqlite_connections_enforce_foreign_keys(app: FastAPI) -> None:
    """SQLite ignores FOREIGN KEY constraints unless each connection switches them on.

    Booking records reference their event, and deleting an event that still has bookings
    must be refused (PLAN §5.3, DEL-02), so the constraint has to be enforced locally too.
    """
    if app.state.engine.dialect.name != "sqlite":
        pytest.skip("SQLite-only setting; PostgreSQL always enforces foreign keys")
    with app.state.engine.connect() as connection:
        enforced = connection.exec_driver_sql("PRAGMA foreign_keys").scalar()

    assert enforced == 1
