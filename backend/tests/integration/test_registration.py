from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.main import app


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
