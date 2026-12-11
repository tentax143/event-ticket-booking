"""add check constraints

Revision ID: 838598f52035
Revises: 891e883341ce
Create Date: 2026-12-11 12:37:33.874856

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "838598f52035"
down_revision: str | Sequence[str] | None = "891e883341ce"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# CONC-04. Written by hand: autogenerate does not detect CHECK constraints. The SQL is spelled out
# here (not imported from the models) so this migration stays as it was when it was written.
CHECKS = {
    "users": {"ck_users_role_allowed": "role IN ('user', 'admin')"},
    "events": {
        "ck_events_seats_available_non_negative": "seats_available >= 0",
        "ck_events_ticket_price_paise_non_negative": "ticket_price_paise >= 0",
        "ck_events_category_allowed": (
            "category IN ('concert', 'conference', 'sports', 'theatre', 'other')"
        ),
    },
    "bookings": {
        "ck_bookings_tickets_positive": "tickets >= 1",
        "ck_bookings_status_allowed": "status IN ('confirmed', 'cancelled')",
    },
}


def upgrade() -> None:
    """Upgrade schema."""
    for table, checks in CHECKS.items():
        with op.batch_alter_table(table, schema=None) as batch_op:
            for name, condition in checks.items():
                batch_op.create_check_constraint(op.f(name), condition)


def downgrade() -> None:
    """Downgrade schema."""
    for table, checks in reversed(CHECKS.items()):
        with op.batch_alter_table(table, schema=None) as batch_op:
            for name in checks:
                batch_op.drop_constraint(op.f(name), type_="check")
