"""CHECK constraints (PLAN §5.3, CONC-04): the database refuses impossible values by itself.

They are a backstop behind the conditional statements of CONC-03: they stop negative counts and
unknown states, not lost updates. Each statement here bypasses the app and must be refused.
"""

from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from tests.support import book_tickets

IMPOSSIBLE_VALUES = [
    pytest.param("UPDATE events SET seats_available = -1", id="negative-seats"),
    pytest.param("UPDATE events SET ticket_price_paise = -1", id="negative-price"),
    pytest.param("UPDATE events SET category = 'jazz'", id="unknown-category"),
    pytest.param("UPDATE bookings SET tickets = 0", id="zero-tickets"),
    pytest.param("UPDATE bookings SET status = 'refunded'", id="unknown-status"),
    pytest.param("UPDATE users SET role = 'owner'", id="unknown-role"),
]


@pytest.mark.parametrize("statement", IMPOSSIBLE_VALUES)
def test_the_database_refuses_impossible_values(
    app: FastAPI,
    client: TestClient,
    user_token: str,
    make_event: Callable[..., dict],
    statement: str,
) -> None:
    """CONC-04: seats >= 0, price >= 0, tickets >= 1, and only the known category/status/role."""
    event = make_event()
    book_tickets(client, user_token, event["id"])

    with app.state.engine.connect() as connection, pytest.raises(IntegrityError):
        connection.execute(text(statement))
