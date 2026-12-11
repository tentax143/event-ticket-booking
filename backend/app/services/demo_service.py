"""Demo events for screenshots and for evaluators trying the app (PLAN §9, ``seed-demo``)."""

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone

from app.models import Category
from app.schemas.event import EventCreate
from app.services.errors import EventCodeTakenError
from app.services.event_service import EventService

# Demo venues are in India, so start times are wall-clock times there (IST has no daylight saving).
IST = timezone(timedelta(hours=5, minutes=30), "IST")


@dataclass(frozen=True)
class DemoEvent:
    """One demo event; it starts ``days_ahead`` days after the seed runs, at ``local_time`` IST."""

    code: str
    name: str
    venue: str
    category: Category
    days_ahead: int
    local_time: time
    ticket_price_paise: int
    seats: int

    def starts_at(self, now: datetime) -> datetime:
        """The start: ``days_ahead`` calendar days after ``now``'s IST date, at ``local_time``."""
        day = now.astimezone(IST).date() + timedelta(days=self.days_ahead)
        return datetime.combine(day, self.local_time, tzinfo=IST)


# Every category is covered and one event is sold out (0 seats), so each state can be seen.
DEMO_EVENTS = (
    DemoEvent(
        code="DEMO-FOODFEST",
        name="Street Food Carnival",
        venue="Marina Grounds, Chennai",
        category=Category.OTHER,
        days_ahead=3,
        local_time=time(12, 0),
        ticket_price_paise=19_900,
        seats=500,
    ),
    DemoEvent(
        code="DEMO-ROCK",
        name="Midnight Rock Festival",
        venue="Riverside Arena, Pune",
        category=Category.CONCERT,
        days_ahead=5,
        local_time=time(19, 30),
        ticket_price_paise=149_900,
        seats=250,
    ),
    DemoEvent(
        code="DEMO-HAMLET",
        name="Hamlet: An Evening of Shakespeare",
        venue="Rangmanch Theatre, New Delhi",
        category=Category.THEATRE,
        days_ahead=7,
        local_time=time(19, 0),
        ticket_price_paise=65_000,
        seats=120,
    ),
    DemoEvent(
        code="DEMO-CRICKET",
        name="City Cricket League Final",
        venue="Lakeside Stadium, Kolkata",
        category=Category.SPORTS,
        days_ahead=9,
        local_time=time(18, 0),
        ticket_price_paise=79_900,
        seats=1_000,
    ),
    DemoEvent(
        code="DEMO-DEVSUMMIT",
        name="Bengaluru Developer Summit",
        venue="Tech Park Convention Centre, Bengaluru",
        category=Category.CONFERENCE,
        days_ahead=12,
        local_time=time(9, 30),
        ticket_price_paise=299_900,
        seats=400,
    ),
    DemoEvent(
        code="DEMO-JAZZ",
        name="Jazz by the Bay",
        venue="Seaside Amphitheatre, Goa",
        category=Category.CONCERT,
        days_ahead=14,
        local_time=time(20, 0),
        ticket_price_paise=120_000,
        seats=0,
    ),
)


@dataclass
class SeedReport:
    """The demo codes ``seed`` created, and those it skipped because the code was taken."""

    created: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


class DemoService:
    """Adds the demo events through EventService, so they obey every create rule (EVT-01…03)."""

    def __init__(self, events: EventService) -> None:
        self._events = events

    def seed(self, now: datetime) -> SeedReport:
        """Create each demo event whose code is free; safe to re-run.

        An event whose code already exists is skipped and never changed, so an admin's edits to
        a demo event survive a re-run, and a demo event that was deleted is created again.
        """
        report = SeedReport()
        for demo in DEMO_EVENTS:
            try:
                self._events.create(
                    EventCreate(
                        code=demo.code,
                        name=demo.name,
                        venue=demo.venue,
                        category=demo.category,
                        starts_at=demo.starts_at(now),
                        ticket_price_paise=demo.ticket_price_paise,
                        seats_available=demo.seats,
                    )
                )
            except EventCodeTakenError:
                report.skipped.append(demo.code)
            else:
                report.created.append(demo.code)
        return report
