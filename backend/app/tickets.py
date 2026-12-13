from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from app.authorization import require_admin
from app.booking_model import Booking, Ticket
from app.bookings import CurrentUser
from app.events import DbSession, Event

router = APIRouter(prefix="/api", tags=["tickets"])
staff = APIRouter(prefix="/tickets", dependencies=[Depends(require_admin)])


class PassView(BaseModel):
    number: UUID | None
    holder: str
    status: str
    ordinal: int


@router.get("/bookings/{booking_id}/tickets")
def passes(
    booking_id: UUID, user: CurrentUser, session: DbSession, response: Response
) -> list[PassView]:
    response.headers["Cache-Control"] = "no-store"
    rows = session.scalars(
        select(Ticket)
        .join(Booking)
        .where(Booking.user_id == user.id, Booking.id == booking_id)
        .order_by(Ticket.ordinal)
    ).all()
    if not rows:
        raise HTTPException(404, "Booking not found")
    return [
        PassView(
            number=None if row.status == "cancelled" else row.number,
            holder=user.email_key,
            status=row.status,
            ordinal=row.ordinal,
        )
        for row in rows
    ]


class GateEvent(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    code: str


@staff.get("/events")
def gate_events(session: DbSession) -> list[GateEvent]:
    # Staff may still admit attendees after the scheduled start.
    return list(session.scalars(select(Event).order_by(Event.scheduled_at.desc())))


class Entry(BaseModel):
    number: UUID
    event_id: UUID


class EntryResult(BaseModel):
    event_name: str
    status: str
    matches: bool


def check_entry(data: Entry, session: DbSession, admit: bool) -> EntryResult:
    query = select(Booking).join(Ticket).where(Ticket.number == data.number)
    if admit:
        # Cancellation locks this same booking. Read ticket status after the lock.
        query = query.with_for_update(of=Booking)
    booking = session.scalar(query)
    if booking is None:
        raise HTTPException(404, "Unknown ticket")
    ticket = session.get(Ticket, data.number)
    matches = booking.event_id == data.event_id
    if admit:
        if not matches:
            raise HTTPException(409, "Ticket belongs to another event")
        if ticket.status != "confirmed" or booking.status != "confirmed":
            raise HTTPException(409, "Ticket already used or cancelled")
        ticket.status = "used"
        ticket.used_at = datetime.now(UTC)
    result = EntryResult(
        event_name=booking.event_name, status=ticket.status, matches=matches
    )
    if admit:
        session.commit()
    return result


@staff.post("/lookup")
def lookup(data: Entry, session: DbSession) -> EntryResult:
    return check_entry(data, session, False)


@staff.post("/verify")
def verify(data: Entry, session: DbSession) -> EntryResult:
    return check_entry(data, session, True)


router.include_router(staff)
