from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.users import User


def test_visitor_can_register_as_a_normal_user():
    email = f"visitor-{uuid4().hex}@example.com"
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register",
            json={"email": email, "password": "Example-only-passphrase!42"},
        )

    assert response.status_code == 201
    user = response.json()
    assert set(user) == {"id", "email", "role"}
    assert UUID(user["id"]).int != 0
    assert user["email"] == email
    assert user["role"].lower() == "user"


def test_registration_rejects_client_supplied_admin_role(isolate_http_writes):
    email = f"Visitor-{uuid4().hex}@example.com"
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register",
            json={
                "email": email,
                "password": "Example-only-passphrase!42",
                "role": "admin",
            },
        )

    assert response.status_code == 422
    account = select(User.id).where(User.email_key == email.lower())
    assert isolate_http_writes.scalar(account) is None
