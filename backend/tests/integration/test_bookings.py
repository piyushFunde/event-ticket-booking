from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import jwt_settings
from app.events import Event
from app.login import access_token
from app.main import app
from app.users import User


def new_user(role="user"):
    return User(
        email_key=f"{uuid4().hex}@example.com", password_hash="unused", role=role
    )


def headers(user):
    return {"Authorization": "Bearer " + access_token(user.id, jwt_settings())}


def new_event(seats=2):
    return Event(
        code=uuid4().hex,
        name="Recital",
        venue="Hall",
        category="Music",
        scheduled_at=datetime.now(UTC) + timedelta(days=1),
        ticket_price=Decimal("10.25"),
        available_seats=seats,
    )


@pytest.fixture
def inventory(isolate_http_writes):
    session = isolate_http_writes
    owner, other, admin = new_user(), new_user(), new_user("admin")
    event = new_event()
    session.add_all([owner, other, admin, event])
    session.flush()
    with TestClient(app) as client:
        yield client, event, headers(owner), headers(other), headers(admin), session


def test_booking_and_private_history(inventory):
    client, event, owner, other, admin, session = inventory
    path = f"/api/events/{event.id}"
    assert client.post(path + "/book", json={"tickets": 1}).status_code == 401
    response = client.post(path + "/book", json={"tickets": 2}, headers=owner)
    assert response.status_code == 201
    booking = response.json()
    assert booking["tickets"] == 2
    assert booking["unit_price"] == "10.25"
    assert booking["total_price"] == "20.50"
    assert booking["status"] == "confirmed"
    session.refresh(event)
    assert event.available_seats == 0
    assert (
        client.post(path + "/book", json={"tickets": 1}, headers=other).status_code
        == 409
    )
    assert client.delete(path, headers=admin).status_code == 409
    event.ticket_price = Decimal("17.50")
    session.flush()
    assert client.get("/api/bookings/me").status_code == 401
    assert client.get("/api/bookings/me", headers=owner).json() == [booking]
    assert client.get("/api/bookings/me", headers=other).json() == []


def test_invalid_booking_preserves_inventory(inventory):
    client, event, owner, _, _, session = inventory
    path = f"/api/events/{event.id}/book"
    for quantity in [0, -1, 1.5, True, "1", None]:
        assert (
            client.post(path, json={"tickets": quantity}, headers=owner).status_code
            == 422
        )
    assert client.post(path, json={"tickets": 3}, headers=owner).status_code == 409
    assert (
        client.post(
            f"/api/events/{uuid4()}/book", json={"tickets": 1}, headers=owner
        ).status_code
        == 404
    )
    event.scheduled_at = datetime.now(UTC) - timedelta(hours=1)
    session.flush()
    assert client.post(path, json={"tickets": 1}, headers=owner).status_code == 409
    session.refresh(event)
    assert event.available_seats == 2
    assert client.get("/api/bookings/me", headers=owner).json() == []
