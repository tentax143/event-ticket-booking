"""Ticket bookings."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import BigInteger, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import UTCDateTime
from app.models.event import Event


class BookingStatus(StrEnum):
    """A booking is confirmed when made; cancelling it (Slice 11) is the only change."""

    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class Booking(Base):
    """Tickets one user booked for one event, priced when booked (PLAN §5.3)."""

    __tablename__ = "bookings"
    # MY-01 lists a user's bookings newest first.
    __table_args__ = (Index("ix_bookings_user_id_booked_at", "user_id", "booked_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    # RESTRICT: an event with bookings cannot be deleted, so booking records are kept (DEL-02).
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="RESTRICT"), index=True)
    tickets: Mapped[int]
    unit_price_paise: Mapped[int] = mapped_column(BigInteger)
    total_price_paise: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(16))
    booked_at: Mapped[datetime] = mapped_column(UTCDateTime())
    # Set when the booking is cancelled (CAN-01); the row itself is never deleted (CAN-06).
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    event: Mapped[Event] = relationship()
