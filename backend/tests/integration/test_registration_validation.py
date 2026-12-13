from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import app
from app.users import User


def test_registration_normalizes_email(isolate_http_writes):
    email = f"visitor-{uuid4().hex}@example.com"
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register",
            json={"email": f"  {email.upper()}  ", "password": "Example-passphrase!1"},
        )
    assert response.status_code == 201
    assert response.json()["email"] == email
    assert isolate_http_writes.scalar(select(User.id).where(User.email_key == email))


@pytest.mark.parametrize(
    "invalid", ["malformed-email", "missing-email", "missing-password"]
)
def test_invalid_registration_creates_no_account(invalid, isolate_http_writes):
    password = "Private-" + uuid4().hex
    body = {"email": f"{uuid4().hex}@example.com", "password": password}
    if invalid == "malformed-email":
        body["email"] = f"invalid-{uuid4().hex}"
    elif invalid == "missing-email":
        del body["email"]
    else:
        del body["password"]

    count_users = select(func.count()).select_from(User)
    before = isolate_http_writes.scalar(count_users)
    with TestClient(app) as client:
        response = client.post("/api/auth/register", json=body)
    assert response.status_code == 422
    assert password not in response.text
    assert isolate_http_writes.scalar(count_users) == before


@pytest.mark.parametrize("missing", ["uppercase", "lowercase", "digit", "symbol"])
def test_incomplete_password_creates_no_account(missing, isolate_http_writes):
    parts = {"uppercase": "A", "lowercase": "a", "digit": "1", "symbol": "!"}
    del parts[missing]
    password = "".join(parts.values()) * 4
    email = f"{uuid4().hex}@example.com"
    with TestClient(app) as client:
        result = client.post(
            "/api/auth/register", json={"email": email, "password": password}
        )
    assert result.status_code == 422
    assert password not in result.text
    assert (
        isolate_http_writes.scalar(select(User.id).where(User.email_key == email))
        is None
    )


@pytest.mark.parametrize(
    ("length", "status"), [(7, 422), (8, 201), (128, 201), (129, 422)]
)
def test_password_length_boundaries(length, status, isolate_http_writes):
    email = f"{uuid4().hex}@example.com"
    # Base compliant password (8 chars); pad with 'x' beyond that
    base = "Aa1!"
    padding = "x" * max(0, length - len(base))
    password = (base + padding)[:length] if length >= len(base) else ("x" * length)
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register", json={"email": email, "password": password}
        )
    assert response.status_code == status
    assert password not in response.text
    account = isolate_http_writes.scalar(select(User.id).where(User.email_key == email))
    assert (account is not None) == (status == 201)
