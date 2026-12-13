from secrets import token_urlsafe
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import update

from app.main import app
from app.users import User


def test_login_reports_current_role_for_navigation(isolate_http_writes):
    data = {
        "email": f"{uuid4().hex}@example.com",
        "password": "Aa1!" + token_urlsafe(24),
    }
    with TestClient(app) as client:
        assert client.post("/api/auth/register", json=data).status_code == 201
        for role in ("user", "admin"):
            result = client.post("/api/auth/login", json=data)
            assert result.status_code == 200
            assert result.headers.get("X-Account-Role") == role
            isolate_http_writes.execute(
                update(User).where(User.email_key == data["email"]).values(role="admin")
            )
