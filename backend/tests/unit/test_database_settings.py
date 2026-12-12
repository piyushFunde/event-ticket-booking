import pytest

from app.config import DatabaseTarget, load_settings


def test_pytest_cannot_load_development_settings():
    with pytest.raises(ValueError, match="test process cannot select"):
        load_settings(DatabaseTarget.DEVELOPMENT)


def test_test_target_refuses_development_database(monkeypatch):
    monkeypatch.setenv("POSTGRES_DB", "event_ticket_booking")
    monkeypatch.setenv("POSTGRES_USER", "booking_test")
    monkeypatch.setenv("POSTGRES_PASSWORD", "example-only")
    monkeypatch.setenv("POSTGRES_PORT", "5434")

    with pytest.raises(ValueError, match="must end in _test"):
        load_settings(DatabaseTarget.TEST)


def test_database_url_preserves_password_characters_without_logging_them(monkeypatch):
    password = "example:@/%"
    monkeypatch.setenv("POSTGRES_DB", "example_test")
    monkeypatch.setenv("POSTGRES_USER", "booking_test")
    monkeypatch.setenv("POSTGRES_PASSWORD", password)
    monkeypatch.setenv("POSTGRES_PORT", "5434")

    settings = load_settings(DatabaseTarget.TEST)
    assert settings.url.drivername == "postgresql+psycopg"
    assert settings.url.password == password
    assert password not in str(settings.url)
    assert password not in repr(settings)
