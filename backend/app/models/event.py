"""Events that tickets can be booked for."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import UTCDateTime


class Category(StrEnum):
    """The fixed list of event categories (PLAN §8.12), stored as the plain string value."""

    CONCERT = "concert"
    CONFERENCE = "conference"
    SPORTS = "sports"
    THEATRE = "theatre"
    OTHER = "other"


class Event(Base):
    """A ticketed event. Money is in integer paise (PLAN §5.3); times are UTC instants."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    venue: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(16))
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
    ticket_price_paise: Mapped[int] = mapped_column(BigInteger)
    seats_available: Mapped[int]

    def has_started(self, now: datetime) -> bool:
        """PLAN §8.2: an event has started from its start time on, exactly ``now`` included."""
        return self.starts_at <= now
