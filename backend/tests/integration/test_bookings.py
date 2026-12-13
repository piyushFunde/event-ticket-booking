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
    return {
        "Authorization": "Bearer " + access_token(user.id, user.role, jwt_settings())
    }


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


def test_cancel_once_by_owner_before_start(inventory):
    client, event, owner, other, admin, session = inventory
    path = f"/api/events/{event.id}"
    booking = client.post(path + "/book", json={"tickets": 2}, headers=owner).json()
    cancel = f"/api/bookings/{booking['id']}/cancel"
    assert client.post(cancel).status_code == 401
    assert client.post(cancel, headers=other).status_code == 404
    assert (
        client.post(f"/api/bookings/{uuid4()}/cancel", headers=owner).status_code == 404
    )
    session.refresh(event)
    assert event.available_seats == 0
    response = client.post(cancel, headers=owner)
    assert response.status_code == 200
    assert response.json() == booking | {"status": "cancelled"}
    assert client.post(cancel, headers=owner).status_code == 409
    session.refresh(event)
    assert event.available_seats == 2
    assert client.get("/api/bookings/me", headers=owner).json() == [response.json()]
    assert client.delete(path, headers=admin).status_code == 409


def test_started_event_cannot_be_cancelled(inventory):
    client, event, owner, _, _, session = inventory
    booking = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 1}, headers=owner
    ).json()
    session.refresh(event)
    event.scheduled_at = datetime.now(UTC) - timedelta(minutes=1)
    session.flush()
    response = client.post(f"/api/bookings/{booking['id']}/cancel", headers=owner)
    assert response.status_code == 409
    session.refresh(event)
    assert event.available_seats == 1


def test_only_admin_can_add_valid_seats(inventory):
    client, event, owner, _, admin, session = inventory
    path = f"/api/events/{event.id}"
    add = path + "/add-seats"
    assert client.post(add, json={"seats": 1}).status_code == 401
    assert client.post(add, json={"seats": 1}, headers=owner).status_code == 403
    for seats in [0, -1, True, 1.5, "5"]:
        assert client.post(add, json={"seats": seats}, headers=admin).status_code == 422
    assert (
        client.post(add, json={"seats": 2147483647}, headers=admin).status_code == 409
    )
    assert client.post(add, json={"seats": 50}, headers=admin).status_code == 200
    session.refresh(event)
    assert event.available_seats == 52
    client.post(path + "/book", json={"tickets": 1}, headers=owner)
    payload = {
        "code": event.code,
        "name": event.name,
        "venue": event.venue,
        "category": event.category,
        "scheduled_at": event.scheduled_at.isoformat(),
        "ticket_price": "11.25",
        "available_seats": 52,
    }
    assert client.put(path, json=payload, headers=admin).status_code == 409
    assert (
        client.post(add, json={"seats": 2147483596}, headers=admin).status_code == 409
    )


def test_only_staff_can_list_started_events_for_entry(inventory):
    client, event, owner, _, admin, session = inventory
    event.scheduled_at = datetime.now(UTC) - timedelta(minutes=5)
    session.flush()

    path = "/api/tickets/events"
    assert client.get(path).status_code == 401
    assert client.get(path, headers=owner).status_code == 403
    response = client.get(path, headers=admin)
    assert response.status_code == 200
    assert {
        "id": str(event.id),
        "code": event.code,
        "name": event.name,
    } in response.json()


def test_ticket_preview_is_private_and_does_not_admit(inventory):
    client, event, owner, _, admin, _ = inventory
    booking = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 1}, headers=owner
    )
    assert booking.status_code == 201
    path = f"/api/bookings/{booking.json()['id']}/tickets"
    passes = client.get(path, headers=owner)
    assert passes.status_code == 200
    assert passes.headers["Cache-Control"] == "no-store"
    data = {"event_id": str(event.id), "number": passes.json()[0]["number"]}

    lookup = "/api/tickets/lookup"
    assert client.post(lookup, json=data).status_code == 401
    assert client.post(lookup, json=data, headers=owner).status_code == 403
    preview = client.post(lookup, json=data, headers=admin)
    assert preview.status_code == 200
    assert preview.json() == {
        "event_name": event.name,
        "matches": True,
        "status": "confirmed",
    }
    assert client.get(path, headers=owner).json() == passes.json()


def test_per_seat_entry_and_ownership(inventory):
    client, event, owner, other, admin, session = inventory
    booking = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 2}, headers=owner
    ).json()
    path = f"/api/bookings/{booking['id']}"
    response = client.get(path + "/tickets", headers=owner)
    assert response.status_code == 200
    tickets = response.json()
    assert len(tickets) == len({t["number"] for t in tickets}) == 2
    assert all(
        t["status"] == "confirmed" and t["holder"].endswith("@example.com")
        for t in tickets
    )
    assert client.get(path + "/tickets", headers=other).status_code == 404
    assert client.get(path + "/tickets").status_code == 401
    data = {"event_id": str(event.id), "number": tickets[0]["number"]}
    verify = "/api/tickets/verify"
    assert client.post(verify, json=data, headers=owner).status_code == 403
    assert client.post(verify, json=data).status_code == 401
    assert (
        client.post(
            verify, json=data | {"number": str(uuid4())}, headers=admin
        ).status_code
        == 404
    )
    assert (
        client.post(
            verify, json=data | {"event_id": str(uuid4())}, headers=admin
        ).status_code
        == 409
    )
    preview = client.post("/api/tickets/lookup", json=data, headers=admin).json()
    assert preview["status"] == "confirmed" and preview["event_name"] == event.name
    assert client.post(verify, json=data, headers=admin).json()["status"] == "used"
    assert client.post(verify, json=data, headers=admin).status_code == 409
    assert client.post(path + "/cancel", headers=owner).status_code == 409
    session.refresh(event)
    assert event.available_seats == 0
    assert [
        t["status"] for t in client.get(path + "/tickets", headers=owner).json()
    ] == ["used", "confirmed"]


def test_cancel_invalidates_every_ticket(inventory):
    client, event, owner, _, admin, _ = inventory
    booking = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 2}, headers=owner
    ).json()
    path = f"/api/bookings/{booking['id']}"
    response = client.get(path + "/tickets", headers=owner)
    assert response.status_code == 200
    assert client.post(path + "/cancel", headers=owner).status_code == 200
    for ticket in response.json():
        data = {"number": ticket["number"], "event_id": str(event.id)}
        assert (
            client.post("/api/tickets/verify", json=data, headers=admin).status_code
            == 409
        )
    assert all(
        t["number"] is None and t["status"] == "cancelled"
        for t in client.get(path + "/tickets", headers=owner).json()
    )


@pytest.mark.parametrize(
    "scenario", ["last_seat", "cancel_twice", "add_and_book", "verify_twice"]
)
def test_concurrent_inventory_changes(scenario, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import contextmanager
    from threading import Barrier

    from sqlalchemy import delete, select, text

    from app.booking_model import Booking
    from app.database import get_session

    monkeypatch.delitem(app.dependency_overrides, get_session)
    with contextmanager(get_session)() as session, session.begin():
        event = new_event(1)
        users = [new_user(), new_user(), new_user("admin")]
        session.add_all([event, *users])
        session.flush()
        event_id = event.id
        ids = [user.id for user in users]
        owner, other, admin = map(headers, users)
    path = f"/api/events/{event_id}"
    purchase = (path + "/book", owner, {"tickets": 1})
    try:
        requests = [purchase, (path + "/book", other, {"tickets": 1})]
        if scenario == "verify_twice":
            with TestClient(app) as client:
                result = client.post(path + "/book", headers=owner, json={"tickets": 1})
                issued = client.get(
                    f"/api/bookings/{result.json()['id']}/tickets", headers=owner
                )
                assert issued.status_code == 200
            requests = [
                (
                    "/api/tickets/verify",
                    admin,
                    {"event_id": str(event_id), "number": issued.json()[0]["number"]},
                )
            ] * 2
        if scenario == "cancel_twice":
            with TestClient(app) as client:
                result = client.post(path + "/book", headers=owner, json={"tickets": 1})
                assert result.status_code == 201
            requests = [
                (f"/api/bookings/{result.json()['id']}/cancel", owner, None)
            ] * 2
        if scenario == "add_and_book":
            requests[1] = (path + "/add-seats", admin, {"seats": 5})

        barrier = Barrier(2, timeout=15)
        pids = []

        def independent_session():
            with contextmanager(get_session)() as session:
                pids.append(session.scalar(text("SELECT pg_backend_pid()")))
                barrier.wait()
                yield session

        monkeypatch.setitem(app.dependency_overrides, get_session, independent_session)

        def submit(request):
            url, auth, body = request
            with TestClient(app) as client:
                return client.post(url, headers=auth, json=body).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = sorted(pool.map(submit, requests))
        assert len(set(pids)) == 2
        expected = {
            "verify_twice": ([200, 409], 0, "confirmed"),
            "last_seat": ([201, 409], 0, "confirmed"),
            "cancel_twice": ([200, 409], 1, "cancelled"),
            "add_and_book": ([200, 201], 5, "confirmed"),
        }
        codes, seats, status = expected[scenario]
        assert statuses == codes
        with contextmanager(get_session)() as session:
            assert session.get(Event, event_id).available_seats == seats
            booking = session.scalars(
                select(Booking).where(Booking.event_id == event_id)
            ).one()
            assert booking.status == status
            assert booking.tickets == 1
    finally:
        with contextmanager(get_session)() as session, session.begin():
            session.execute(delete(Booking).where(Booking.event_id == event_id))
            session.execute(delete(Event).where(Event.id == event_id))
            session.execute(delete(User).where(User.id.in_(ids)))
