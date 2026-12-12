from uuid import UUID, uuid4

from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.users import User


def test_duplicate_registration_preserves_original_account(isolate_http_writes):
    email = f"visitor-{uuid4().hex}@example.com"
    password = "Original-example-passphrase!1"
    with TestClient(app) as client:
        first = client.post(
            "/api/auth/register", json={"email": email, "password": password}
        )
        assert first.status_code == 201
        duplicate = client.post(
            "/api/auth/register",
            json={"email": email.upper(), "password": "Different-example-passphrase!2"},
        )

    assert duplicate.status_code == 409
    account = isolate_http_writes.scalars(
        select(User).where(User.email_key == email)
    ).one()
    assert account.id == UUID(first.json()["id"])
    assert account.role == "user"
    assert PasswordHasher().verify(account.password_hash, password)
