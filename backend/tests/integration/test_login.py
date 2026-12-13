from secrets import token_urlsafe
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import jwt_settings
from app.main import app


def test_registered_user_can_log_in():
    credentials = {
        "email": f"{uuid4().hex}@example.com",
        "password": "Aa1!" + token_urlsafe(24),
    }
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


@pytest.mark.parametrize("unknown_account", [False, True])
def test_invalid_credentials_receive_generic_denial(unknown_account):
    credentials = {
        "email": f"{uuid4().hex}@example.com",
        "password": "Aa1!" + token_urlsafe(24),
    }
    with TestClient(app) as client:
        if not unknown_account:
            assert (
                client.post("/api/auth/register", json=credentials).status_code == 201
            )
            credentials["password"] = "Aa1!" + token_urlsafe(24)
        response = client.post("/api/auth/login", json=credentials)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Invalid credentials"}


def test_login_issues_signed_token_with_fifteen_minute_lifetime():
    credentials = {
        "email": f"{uuid4().hex}@example.com",
        "password": "Aa1!" + token_urlsafe(24),
    }
    with TestClient(app) as client:
        registration = client.post("/api/auth/register", json=credentials)
        assert registration.status_code == 201
        response = client.post("/api/auth/login", json=credentials)

    assert response.status_code == 200
    key = bytes.fromhex(jwt_settings().signing_secret.get_secret_value())
    claims = jwt.decode(response.json()["access_token"], key, algorithms=["HS256"])
    assert set(claims) == {"sub", "role", "iat", "exp"}
    assert claims["sub"] == registration.json()["id"]
    assert claims["role"] == "user"
    assert claims["exp"] - claims["iat"] == 900
