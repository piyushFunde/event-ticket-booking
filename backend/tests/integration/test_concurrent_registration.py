from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import event, select, text

from app.database import get_session
from app.main import app
from app.users import User


def test_concurrent_registrations_commit_one_account(committed_email, monkeypatch):
    ready_to_insert = Barrier(2, timeout=15)
    backend_pids = []

    def synchronize_flush(session, flush_context, instances):
        backend_pids.append(
            session.connection().scalar(text("SELECT pg_backend_pid()"))
        )
        ready_to_insert.wait()

    def concurrent_session():
        with contextmanager(get_session)() as session:
            event.listen(session, "before_flush", synchronize_flush, once=True)
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_session, concurrent_session)

    def submit(email):
        with TestClient(app) as client:
            return client.post(
                "/api/auth/register",
                json={"email": email, "password": "Concurrent-example-passphrase!1"},
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(submit, (committed_email, committed_email.upper())))

    assert len(set(backend_pids)) == 2
    assert sorted(response.status_code for response in responses) == [201, 409]
    winner = next(
        response.json() for response in responses if response.status_code == 201
    )
    with contextmanager(get_session)() as session:
        account = session.scalars(
            select(User).where(User.email_key == committed_email)
        ).one()
        assert account.id == UUID(winner["id"])
