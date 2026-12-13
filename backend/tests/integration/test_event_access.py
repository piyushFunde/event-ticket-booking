from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.config import jwt_settings
from app.main import app
from app.users import User


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


@pytest.fixture
def account(client):
    credentials = {
        "email": f"{uuid4().hex}@example.com",
        "password": "Aa1!" + token_urlsafe(24),
    }
    registration = client.post("/api/auth/register", json=credentials)
    assert registration.status_code == 201
    login = client.post("/api/auth/login", json=credentials)
    assert login.status_code == 200
    return UUID(registration.json()["id"]), login.json()["access_token"]


@pytest.mark.parametrize(
    "kind", ["missing", "malformed", "expired", "tampered", "deleted"]
)
def test_events_reject_invalid_bearer_credentials(
    client, account, isolate_http_writes, kind
):
    user_id, token = account
    if kind == "malformed":
        token = "invalid"
    if kind == "expired":
        now = datetime.now(UTC)
        token = jwt.encode(
            {
                "sub": str(user_id),
                "iat": now - timedelta(minutes=16),
                "exp": now - timedelta(minutes=1),
            },
            bytes.fromhex(jwt_settings().signing_secret.get_secret_value()),
            algorithm="HS256",
        )
    if kind == "tampered":
        header, payload, signature = token.split(".")
        replacement = "A" if signature[0] != "A" else "B"
        token = ".".join((header, payload, replacement + signature[1:]))
    if kind == "deleted":
        isolate_http_writes.execute(delete(User).where(User.id == user_id))
    headers = {} if kind == "missing" else {"Authorization": f"Bearer {token}"}

    response = client.get("/api/events", headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_events_accept_token_for_current_account(client, account):
    _, token = account
    response = client.get("/api/events", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.fixture
def event_body():
    return {
        "code": uuid4().hex,
        "name": "Jazz Night",
        "venue": "City Hall",
        "category": "Music",
        "scheduled_at": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
        "ticket_price": "12.30",
        "available_seats": 50,
    }


@pytest.fixture
def user_headers(account):
    return {"Authorization": f"Bearer {account[1]}"}


@pytest.fixture
def admin_headers(account, user_headers, isolate_http_writes):
    # Promote in the database after login to exercise current-role authorization.
    isolate_http_writes.execute(
        update(User).where(User.id == account[0]).values(role="admin")
    )
    return user_headers


@pytest.mark.parametrize(
    "method,path",
    [
        ("POST", "/api/events"),
        ("PUT", "/api/events/{id}"),
        ("DELETE", "/api/events/{id}"),
    ],
)
def test_event_writes_require_admin(client, user_headers, event_body, method, path):
    path = path.format(id=uuid4())
    assert client.request(method, path, json=event_body).status_code == 401
    assert (
        client.request(method, path, json=event_body, headers=user_headers).status_code
        == 403
    )


def test_admin_event_lifecycle(client, admin_headers, event_body):
    created = client.post("/api/events", json=event_body, headers=admin_headers)
    assert created.status_code == 201
    assert created.json()["ticket_price"] == "12.30"
    event_id = created.json()["id"]
    path = f"/api/events/{event_id}"
    assert (
        client.post("/api/events", json=event_body, headers=admin_headers).status_code
        == 409
    )
    invalid = event_body | {"available_seats": -1, "ticket_price": "12.001"}
    assert client.put(path, json=invalid, headers=admin_headers).status_code == 422
    changed = client.put(
        path, json=event_body | {"name": "Jazz Matinee"}, headers=admin_headers
    )
    assert changed.status_code == 200
    listed = client.get("/api/events", headers=admin_headers)
    assert any(
        e["id"] == event_id and e["name"] == "Jazz Matinee" for e in listed.json()
    )
    assert client.delete(path, headers=admin_headers).status_code == 204
    assert client.delete(path, headers=admin_headers).status_code == 404
    assert all(
        e["id"] != event_id
        for e in client.get("/api/events", headers=admin_headers).json()
    )


def test_event_search_combines_filters_and_excludes_past_events(
    client, admin_headers, event_body
):
    past_time = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    for changes in (
        {},
        {"venue": "Town Hall"},
        {"ticket_price": "99"},
        {"category": "Comedy"},
        {"name": "Rock Concert"},
        {"scheduled_at": (datetime.now(UTC) + timedelta(days=8)).isoformat()},
        {"scheduled_at": past_time},
    ):
        result = client.post(
            "/api/events",
            json=event_body | {"code": uuid4().hex} | changes,
            headers=admin_headers,
        )
        assert result.status_code == 201
        if not changes:
            match = result.json()["id"]
        if changes.get("scheduled_at") == past_time:
            past_id = result.json()["id"]
    listing = client.get("/api/events", headers=admin_headers)
    assert listing.status_code == 200
    assert past_id not in {e["id"] for e in listing.json()}
    assert client.get("/api/events/search").status_code == 401
    response = client.get(
        "/api/events/search",
        headers=admin_headers,
        params={
            "name": "jazz",
            "venue": "city",
            "category": "music",
            "date_from": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
            "date_to": (datetime.now(UTC) + timedelta(days=3)).isoformat(),
            "min_price": "12.30",
            "max_price": "12.30",
        },
    )
    assert response.status_code == 200
    assert [e["id"] for e in response.json()] == [match]
    assert (
        client.get(
            "/api/events/search",
            headers=admin_headers,
            params={"min_price": "20", "max_price": "10"},
        ).status_code
        == 422
    )


def test_offline_admin_provisioning_creates_a_new_account(client, isolate_http_writes):
    from app.provision_admin import provision_admin
    from app.registration import EmailAlreadyRegistered, RegistrationRequest

    credentials = RegistrationRequest(
        email=f"{uuid4().hex}@example.com", password="Aa1!" + token_urlsafe(24)
    )
    with Session(
        isolate_http_writes.connection(), join_transaction_mode="create_savepoint"
    ) as session:
        provision_admin(credentials, session)
        with pytest.raises(EmailAlreadyRegistered):
            provision_admin(credentials, session)
    login = client.post(
        "/api/auth/login",
        json=credentials.model_dump()
        | {
            "password": credentials.password.get_secret_value(),
        },
    )
    assert login.status_code == 200
    user = isolate_http_writes.scalar(
        select(User).where(User.email_key == credentials.email)
    )
    assert user.role == "admin"
