from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Numeric,
    String,
    UniqueConstraint,
    select,
)
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.authorization import current_user
from app.database import Base, get_session

router = APIRouter(prefix="/api/events", tags=["events"])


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


@router.get("", dependencies=[Depends(current_user)])
def list_events(
    session: Annotated[Session, Depends(get_session)],
) -> list[EventResponse]:
    query = (
        select(Event)
        .where(Event.scheduled_at >= datetime.now(UTC))
        .order_by(Event.scheduled_at, Event.id)
    )
    return [EventResponse.model_validate(event) for event in session.scalars(query)]
