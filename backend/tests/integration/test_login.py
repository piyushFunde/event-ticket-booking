from secrets import token_urlsafe
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def test_registered_user_can_log_in():
    credentials = {"email": f"{uuid4().hex}@example.com", "password": token_urlsafe(24)}
    with TestClient(app) as client:
        registration = client.post("/api/auth/register", json=credentials)
        assert registration.status_code == 201
        assert registration.json()["role"] == "user"
        response = client.post("/api/auth/login", json=credentials)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "token_type"}
    assert isinstance(body["access_token"], str) and body["access_token"].strip()
    assert body["token_type"] == "bearer"
    assert credentials["password"] not in response.text
    assert "$argon2id$" not in response.text
