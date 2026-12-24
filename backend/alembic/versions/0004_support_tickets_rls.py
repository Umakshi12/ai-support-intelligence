"""Enable tenant row-level security for support tickets.

Revision ID: 0004_support_tickets_rls
Revises: 0003_support_tickets
"""
from alembic import op

revision = "0004_support_tickets_rls"
down_revision = "0003_support_tickets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute('ALTER TABLE "support_tickets" ENABLE ROW LEVEL SECURITY')
    op.execute('ALTER TABLE "support_tickets" FORCE ROW LEVEL SECURITY')
    op.execute("""
        CREATE POLICY "support_tickets_tenant_isolation" ON "support_tickets"
        USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), ''))
        WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), ''))
    """)


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    op.execute('DROP POLICY IF EXISTS "support_tickets_tenant_isolation" ON "support_tickets"')
    op.execute('ALTER TABLE "support_tickets" NO FORCE ROW LEVEL SECURITY')
    op.execute('ALTER TABLE "support_tickets" DISABLE ROW LEVEL SECURITY')
