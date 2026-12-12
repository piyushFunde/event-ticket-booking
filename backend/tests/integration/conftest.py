from contextlib import contextmanager
from uuid import uuid4

import pytest
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.database import get_session
from app.main import app
from app.users import User


@pytest.fixture(autouse=True)
def isolate_http_writes(monkeypatch):
    # Keep request commits inside a savepoint on the test's outer transaction.
    with contextmanager(get_session)() as owner:

        def request_session():
            with Session(
                owner.connection(), join_transaction_mode="create_savepoint"
            ) as session:
                yield session

        monkeypatch.setitem(app.dependency_overrides, get_session, request_session)
        yield owner


@pytest.fixture
def committed_email(monkeypatch, isolate_http_writes):
    # Exercise real request commits and clean up only this test's unique account.
    monkeypatch.delitem(app.dependency_overrides, get_session)
    email = f"committed-{uuid4().hex}@example.com"
    try:
        yield email
    finally:
        with contextmanager(get_session)() as session, session.begin():
            session.execute(delete(User).where(User.email_key == email))
