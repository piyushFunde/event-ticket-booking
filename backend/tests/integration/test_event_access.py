from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import UUID, uuid4

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.config import jwt_settings
from app.main import app
from app.users import User


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


@pytest.fixture
def account(client):
    credentials = {"email": f"{uuid4().hex}@example.com", "password": token_urlsafe(24)}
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
