from secrets import token_hex

import pytest
from fastapi.testclient import TestClient

from app.config import DatabaseTarget, load_settings
from app.main import app


def test_readiness():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200


def test_browser_origin(monkeypatch):
    origin = "https://seatline.example"
    monkeypatch.setenv("FRONTEND_ORIGIN", origin)
    from app.main import create_app

    with TestClient(create_app()) as client:
        headers = {
            "Origin": origin,
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "authorization,content-type",
        }
        response = client.options("/api/events", headers=headers)
        assert response.headers["access-control-allow-origin"] == origin
        assert (
            "X-Account-Role"
            in client.get("/health", headers={"Origin": origin}).headers[
                "access-control-expose-headers"
            ]
        )
        headers["Origin"] = "https://other.example"
        assert client.options("/api/events", headers=headers).status_code == 400


def test_production_database_requires_tls(monkeypatch):
    for key, value in {
        "BOOKING_DB_TARGET": "production",
        "POSTGRES_USER": "seatline",
        "POSTGRES_DB": "seatline",
        "POSTGRES_HOST": "db.example",
        "POSTGRES_PORT": "5432",
        "POSTGRES_PASSWORD": token_hex(24),
    }.items():
        monkeypatch.setenv(key, value)
    assert load_settings(DatabaseTarget.PRODUCTION).url.query["sslmode"] == "require"
    monkeypatch.delenv("POSTGRES_HOST")
    with pytest.raises(ValueError):
        load_settings(DatabaseTarget.PRODUCTION)
