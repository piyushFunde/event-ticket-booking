from contextlib import contextmanager
from secrets import token_urlsafe
from uuid import UUID

from argon2 import PasswordHasher, Type, extract_parameters
from fastapi.testclient import TestClient

from app.database import get_session
from app.main import app
from app.users import User


def test_committed_password_is_an_argon2id_hash(committed_email):
    password = "Aa1!" + token_urlsafe(28)
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register", json={"email": committed_email, "password": password}
        )
    assert response.status_code == 201
    with contextmanager(get_session)() as session:
        user = session.get(User, UUID(response.json()["id"]))
        assert user.email_key == committed_email
        assert extract_parameters(user.password_hash).type == Type.ID
        assert PasswordHasher().verify(user.password_hash, password)
