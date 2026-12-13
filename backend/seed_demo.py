"""Run python seed_demo.py from backend/ against the local Compose development DB."""

import json
import os
import secrets
import subprocess
from contextlib import contextmanager
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import PROJECT_ROOT, DatabaseTarget, active_target, load_settings
from app.database import get_session
from app.events import Event, EventRequest
from app.main import app
from app.provision_admin import provision_admin
from app.registration import RegistrationRequest
from app.users import User

EVENTS = [
    (
        "SL27-NEON",
        "Neon Nights Live",
        "Concert",
        "Prism Fields",
        "01-09 19:00",
        799,
        100,
    ),
    (
        "SL27-DEV",
        "DevSummit Pune 2027",
        "Conference",
        "Orchid Forum",
        "01-16 09:30",
        1499,
        60,
    ),
    (
        "SL27-MATCH",
        "Pune Strikers vs Mumbai Meteors",
        "Sports",
        "Comet Stadium",
        "01-23 18:00",
        499,
        2,
    ),
    (
        "SL27-RAIN",
        "The Last Monsoon",
        "Theatre",
        "Cloudburst Playhouse",
        "01-30 19:30",
        650,
        35,
    ),
    (
        "SL27-ACOUSTIC",
        "Acoustic Evening",
        "Concert",
        "Copper Strings Cafe",
        "02-06 18:30",
        399,
        0,
    ),
    (
        "SL27-AI",
        "AI Builders Meetup",
        "Conference",
        "Lattice Hall",
        "02-13 10:00",
        999,
        150,
    ),
    (
        "SL27-RUN",
        "Pune City Marathon",
        "Sports",
        "Sunrise Loop Park",
        "02-21 06:00",
        299,
        200,
    ),
    (
        "SL27-LAUGH",
        "Laugh Out Loud",
        "Theatre",
        "Marigold Stage",
        "02-27 20:00",
        549,
        50,
    ),
]


def compose(*args):
    return subprocess.check_output(
        ["docker", "compose", *args], cwd=PROJECT_ROOT, text=True
    ).strip()


def verify_target(session):
    target = active_target()
    settings = load_settings(target)
    expected = ("127.0.0.1", 5433, "event_ticket_booking", "booking_dev")
    if (
        target != DatabaseTarget.DEVELOPMENT
        or (settings.host, settings.port, settings.db, settings.user) != expected
    ):
        raise SystemExit("Only the Seatline development configuration is allowed")
    context = json.loads(subprocess.check_output(["docker", "context", "inspect"]))[0]
    host = os.getenv("DOCKER_HOST") or context["Endpoints"]["docker"]["Host"]
    if not host.startswith(("npipe:////./pipe/", "unix:///var/run/docker.sock")):
        raise SystemExit("Local Docker required")
    if compose("port", "db", "5432") != "127.0.0.1:5433":
        raise SystemExit("Unexpected development port")
    cluster = compose(
        "exec",
        "-T",
        "db",
        "psql",
        "-U",
        settings.user,
        "-d",
        settings.db,
        "-Atc",
        "SELECT system_identifier FROM pg_control_system()",
    )
    actual = session.execute(
        text(
            "SELECT current_database(), current_user, system_identifier::text FROM pg_control_system()"
        )
    ).one()
    if tuple(actual) != (settings.db, settings.user, cluster):
        raise SystemExit("Database identity does not match local Compose")


@contextmanager
def admin_client(session):
    connection = session.connection()

    def request_session():
        with Session(connection, join_transaction_mode="create_savepoint") as request:
            yield request

    email = f"seed-{uuid4().hex}@example.com"
    password = secrets.token_urlsafe(32) + "aA1!"
    with contextmanager(request_session)() as provision:
        provision_admin(RegistrationRequest(email=email, password=password), provision)
    app.dependency_overrides[get_session] = request_session
    try:
        with TestClient(app) as client:
            login = client.post(
                "/api/auth/login", json={"email": email, "password": password}
            )
            login.raise_for_status()
            client.headers["Authorization"] = "Bearer " + login.json()["access_token"]
            yield client
    finally:
        app.dependency_overrides.pop(get_session)
    # Only this transaction's temporary administrator is removed.
    session.delete(session.scalars(select(User).where(User.email_key == email)).one())


def seed():
    with contextmanager(get_session)() as session, session.begin():
        verify_target(session)
        session.execute(text("SELECT pg_advisory_xact_lock(hashtext('seatline-demo'))"))
        inserted = []
        with admin_client(session) as client:
            for code, name, category, venue, date, price, seats in EVENTS:
                start = datetime.strptime("2027-" + date, "%Y-%m-%d %H:%M").replace(
                    tzinfo=ZoneInfo("Asia/Kolkata")
                )
                existing = session.scalar(select(Event).where(Event.code == code))
                if existing:
                    if existing.name != name:
                        raise ValueError(f"Event code already in use: {code}")
                    continue
                if start <= datetime.now(start.tzinfo):
                    raise ValueError(f"Demo date has passed: {code}")
                payload = EventRequest(
                    code=code,
                    name=name,
                    category=category,
                    venue=venue,
                    scheduled_at=start,
                    ticket_price=price,
                    available_seats=seats,
                )
                response = client.post(
                    "/api/events", json=payload.model_dump(mode="json")
                )
                response.raise_for_status()
                inserted.append(code)
    print("Inserted", len(inserted), *inserted)


if __name__ == "__main__":
    seed()
