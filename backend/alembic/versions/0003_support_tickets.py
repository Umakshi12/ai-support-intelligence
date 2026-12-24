"""Create durable tenant-scoped support tickets.

Revision ID: 0003_support_tickets
Revises: 0002_postgresql_rls
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_support_tickets"
down_revision = "0002_postgresql_rls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "support_tickets",
        sa.Column("ticket_id", sa.String(length=32), primary_key=True),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="received"),
        sa.Column("human_approval_required", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_support_tickets_tenant_id", "support_tickets", ["tenant_id"])
    op.create_index("ix_support_tickets_tenant_created", "support_tickets", ["tenant_id", "created_at"])
    op.create_index("ix_support_tickets_tenant_status", "support_tickets", ["tenant_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_support_tickets_tenant_status", table_name="support_tickets")
    op.drop_index("ix_support_tickets_tenant_created", table_name="support_tickets")
    op.drop_index("ix_support_tickets_tenant_id", table_name="support_tickets")
    op.drop_table("support_tickets")
