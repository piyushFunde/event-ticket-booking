from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import text


def test_ticket_migration_backfills_legacy_bookings_once(isolate_http_writes):
    connection = isolate_http_writes.connection()
    # Transaction-local schema shadows the actual tables during this upgrade.
    connection.execute(text("CREATE SCHEMA ticket_upgrade_test"))
    connection.execute(text("SET LOCAL search_path TO ticket_upgrade_test"))
    connection.execute(
        text("""
        CREATE TABLE bookings (id uuid PRIMARY KEY, tickets int, status text,
                               created_at timestamptz);
        INSERT INTO bookings VALUES (gen_random_uuid(), 2, 'confirmed', now()),
                                    (gen_random_uuid(), 1, 'cancelled', now())
    """)
    )
    revision = ScriptDirectory("migrations").get_revision("d17a20261213")
    assert revision is not None
    with Operations.context(MigrationContext.configure(connection)):
        revision.module.upgrade()
        revision.module.backfill()
    statuses = connection.execute(text("SELECT status FROM tickets ORDER BY status"))
    assert statuses.scalars().all() == ["cancelled", "confirmed", "confirmed"]
