from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg.errors import UniqueViolation
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Numeric,
    String,
    UniqueConstraint,
    func,
    select,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.authorization import current_user, require_admin
from app.booking_model import Booking
from app.database import Base, get_session

router = APIRouter(prefix="/api/events", tags=["events"])
DbSession = Annotated[Session, Depends(get_session)]
Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        UniqueConstraint("code", name="uq_events_code"),
        CheckConstraint("ticket_price >= 0", name="ck_events_ticket_price"),
        CheckConstraint("available_seats >= 0", name="ck_events_available_seats"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(64))
    name: Mapped[str] = mapped_column(String(200))
    venue: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(100))
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ticket_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    available_seats: Mapped[int]


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    code: str
    name: str
    venue: str
    category: str
    scheduled_at: datetime
    ticket_price: Decimal
    available_seats: int


class EventRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
    ]
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    venue: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
    ]
    category: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    scheduled_at: AwareDatetime
    ticket_price: Money
    available_seats: Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)]


class EventFilters(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str | None = Field(None, min_length=1, max_length=200)
    venue: str | None = Field(None, min_length=1, max_length=200)
    category: str | None = Field(None, min_length=1, max_length=100)
    date_from: AwareDatetime | None = None
    date_to: AwareDatetime | None = None
    min_price: Money | None = None
    max_price: Money | None = None

    @model_validator(mode="after")
    def check_ranges(self):
        if (
            self.date_from is not None
            and self.date_to is not None
            and self.date_from > self.date_to
        ):
            raise ValueError("date_from must be on or before date_to")
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("min_price must be at most max_price")
        return self


def upcoming_events():
    return (
        select(Event)
        .where(Event.scheduled_at >= datetime.now(UTC))
        .order_by(Event.scheduled_at, Event.id)
    )


@router.get("", dependencies=[Depends(current_user)])
def list_events(session: DbSession) -> list[EventResponse]:
    return [
        EventResponse.model_validate(event)
        for event in session.scalars(upcoming_events())
    ]


@router.get("/search", dependencies=[Depends(current_user)])
def search_events(
    filters: Annotated[EventFilters, Query()], session: DbSession
) -> list[EventResponse]:
    query = upcoming_events()
    for column, value in (
        (Event.name, filters.name),
        (Event.venue, filters.venue),
        (Event.category, filters.category),
    ):
        if value is not None:
            query = query.where(column.icontains(value, autoescape=True))
    if filters.date_from is not None:
        query = query.where(Event.scheduled_at >= filters.date_from)
    if filters.date_to is not None:
        query = query.where(Event.scheduled_at <= filters.date_to)
    if filters.min_price is not None:
        query = query.where(Event.ticket_price >= filters.min_price)
    if filters.max_price is not None:
        query = query.where(Event.ticket_price <= filters.max_price)
    return [EventResponse.model_validate(event) for event in session.scalars(query)]


def event_for_write(event_id: UUID, session: Session) -> Event:
    event = session.get(Event, event_id, with_for_update=True)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


def persist_event(event: Event, session: Session) -> EventResponse:
    try:
        session.flush()
        result = EventResponse.model_validate(event)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        if (
            isinstance(exc.orig, UniqueViolation)
            and exc.orig.diag.constraint_name == "uq_events_code"
        ):
            raise HTTPException(
                status_code=409, detail="Event code already exists"
            ) from None
        raise
    return result


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
def create_event(request: EventRequest, session: DbSession) -> EventResponse:
    event = Event(**request.model_dump())
    session.add(event)
    return persist_event(event, session)


@router.put("/{event_id}", dependencies=[Depends(require_admin)])
def update_event(
    event_id: UUID, request: EventRequest, session: DbSession
) -> EventResponse:
    event = event_for_write(event_id, session)
    if request.available_seats != event.available_seats and session.scalar(
        select(Booking.id).where(Booking.event_id == event_id).limit(1)
    ):
        raise HTTPException(409, "Use add-seats for events with booking history")
    for field, value in request.model_dump().items():
        setattr(event, field, value)
    return persist_event(event, session)


@router.delete("/{event_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_event(event_id: UUID, session: DbSession) -> None:
    event = event_for_write(event_id, session)
    if session.scalar(select(Booking.id).where(Booking.event_id == event_id).limit(1)):
        raise HTTPException(409, "Event has booking history")
    session.delete(event)
    session.commit()


class SeatAddition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seats: int = Field(strict=True, gt=0, le=2147483647)


@router.post("/{event_id}/add-seats", dependencies=[Depends(require_admin)])
def add_seats(
    event_id: UUID, request: SeatAddition, session: DbSession
) -> EventResponse:
    event = event_for_write(event_id, session)
    # Reserve integer capacity for every outstanding cancellation.
    sold = (
        session.scalar(
            select(func.sum(Booking.tickets)).where(
                Booking.event_id == event_id, Booking.status == "confirmed"
            )
        )
        or 0
    )
    if event.available_seats + sold + request.seats > 2147483647:
        raise HTTPException(409, "Seat capacity exceeded")
    event.available_seats += request.seats
    return persist_event(event, session)
