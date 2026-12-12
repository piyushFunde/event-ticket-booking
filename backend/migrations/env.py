from alembic import context
from sqlalchemy import create_engine, pool

from app.config import DatabaseTarget, load_settings
from app.events import Event

target_name = context.get_x_argument(as_dictionary=True).get("target")
if target_name not in DatabaseTarget:
    raise ValueError(
        "Choose an Alembic target with -x target=development or -x target=test"
    )
settings = load_settings(DatabaseTarget(target_name))

if context.is_offline_mode():
    context.configure(
        url=settings.url, target_metadata=Event.metadata, literal_binds=True
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(settings.url, poolclass=pool.NullPool, hide_parameters=True)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Event.metadata)
        with context.begin_transaction():
            context.run_migrations()
