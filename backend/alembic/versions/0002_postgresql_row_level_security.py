"""Enable tenant-isolating PostgreSQL row-level security policies.

Revision ID: 0002_postgresql_rls
Revises: 0001_initial_schema
"""
from alembic import op

revision = "0002_postgresql_rls"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None

TENANT_TABLES = (
    "knowledge_sources",
    "knowledge_chunks",
    "knowledge_embeddings",
    "answer_drafts",
    "review_audit_events",
)


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for table in TENANT_TABLES:
        policy = f"{table}_tenant_isolation"
        op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
        op.execute(f"""
            CREATE POLICY "{policy}" ON "{table}"
            USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), ''))
            WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), ''))
        """)


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for table in reversed(TENANT_TABLES):
        policy = f"{table}_tenant_isolation"
        op.execute(f'DROP POLICY IF EXISTS "{policy}" ON "{table}"')
        op.execute(f'ALTER TABLE "{table}" NO FORCE ROW LEVEL SECURITY')
        op.execute(f'ALTER TABLE "{table}" DISABLE ROW LEVEL SECURITY')
