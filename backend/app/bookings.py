from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.authorization import current_user
from app.booking_model import Booking
from app.events import DbSession, Event, event_for_write
from app.users import User

router = APIRouter(prefix="/api", tags=["bookings"])
CurrentUser = Annotated[User, Depends(current_user)]
Quantity = Annotated[int, Field(strict=True, gt=0, le=2147483647)]


class Purchase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tickets: Quantity


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    event_id: UUID
    event_code: str
    event_name: str
    venue: str
    scheduled_at: datetime
    tickets: int
    unit_price: Decimal
    total_price: Decimal
    created_at: datetime
    status: str


def require_upcoming(event: Event):
    if event.scheduled_at <= datetime.now(UTC):
        raise HTTPException(409, "Event has started")


def save_booking(session: DbSession, booking: Booking) -> BookingResponse:
    session.flush()
    result = BookingResponse.model_validate(booking)
    session.commit()
    return result


@router.post("/events/{event_id}/book", status_code=201)
def book(
    event_id: UUID, request: Purchase, user: CurrentUser, session: DbSession
) -> BookingResponse:
    event = event_for_write(event_id, session)
    require_upcoming(event)
    if request.tickets > event.available_seats:
        raise HTTPException(409, "Insufficient seats")
    event.available_seats -= request.tickets
    booking = Booking(
        user_id=user.id,
        event_id=event.id,
        event_code=event.code,
        event_name=event.name,
        venue=event.venue,
        scheduled_at=event.scheduled_at,
        tickets=request.tickets,
        unit_price=event.ticket_price,
        total_price=event.ticket_price * request.tickets,
    )
    session.add(booking)
    return save_booking(session, booking)


@router.get("/bookings/me")
def my_bookings(user: CurrentUser, session: DbSession) -> list[BookingResponse]:
    query = (
        select(Booking)
        .where(Booking.user_id == user.id)
        .order_by(Booking.created_at.desc(), Booking.id)
    )
    return [BookingResponse.model_validate(row) for row in session.scalars(query)]
