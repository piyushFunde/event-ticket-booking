from contextlib import contextmanager

import pytest
from sqlalchemy.orm import Session

from app.database import get_session
from app.main import app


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
