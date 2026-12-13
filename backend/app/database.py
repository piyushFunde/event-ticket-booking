from collections.abc import Iterator
from functools import cache

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DatabaseTarget, active_target, load_settings


class Base(DeclarativeBase):
    pass


@cache
def _session_factory(target: DatabaseTarget) -> sessionmaker[Session]:
    engine = create_engine(
        load_settings(target).url, hide_parameters=True, pool_pre_ping=True
    )
    return sessionmaker(engine)


def get_session() -> Iterator[Session]:
    factory = _session_factory(active_target())
    with factory() as session:
        yield session
