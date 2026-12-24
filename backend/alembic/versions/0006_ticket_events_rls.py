"""Enable tenant row-level security for ticket lifecycle events.

Revision ID: 0006_ticket_events_rls
Revises: 0005_ticket_status_events
"""
from alembic import op

revision = "0006_ticket_events_rls"
down_revision = "0005_ticket_status_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute('ALTER TABLE "ticket_status_events" ENABLE ROW LEVEL SECURITY')
    op.execute('ALTER TABLE "ticket_status_events" FORCE ROW LEVEL SECURITY')
    op.execute("""
        CREATE POLICY "ticket_status_events_tenant_isolation" ON "ticket_status_events"
        USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), ''))
        WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), ''))
    """)


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute('DROP POLICY IF EXISTS "ticket_status_events_tenant_isolation" ON "ticket_status_events"')
    op.execute('ALTER TABLE "ticket_status_events" NO FORCE ROW LEVEL SECURITY')
    op.execute('ALTER TABLE "ticket_status_events" DISABLE ROW LEVEL SECURITY')
