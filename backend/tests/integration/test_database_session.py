from contextlib import contextmanager

from sqlalchemy import text

from app.database import get_session

request_session = contextmanager(get_session)


def test_requests_get_separate_postgresql_connections():
    with request_session() as first, request_session() as second:
        assert first.scalar(text("SELECT current_database()")).endswith("_test")
        assert first.scalar(text("SELECT pg_backend_pid()")) != second.scalar(
            text("SELECT pg_backend_pid()")
        )


def test_ending_request_rolls_back_uncommitted_work():
    with request_session() as writer:
        # PostgreSQL large objects are transactional and require no application tables.
        oid = writer.scalar(text("SELECT lo_create(0)"))
        connection = writer.connection()

    assert connection.closed
    with request_session() as reader:
        assert not reader.scalar(
            text(
                "SELECT EXISTS (SELECT 1 FROM pg_largeobject_metadata WHERE oid = :oid)"
            ),
            {"oid": oid},
        )
