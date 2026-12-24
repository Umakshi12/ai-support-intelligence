"""Create append-only support ticket lifecycle history.

Revision ID: 0005_ticket_status_events
Revises: 0004_support_tickets_rls
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_ticket_status_events"
down_revision = "0004_support_tickets_rls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ticket_status_events",
        sa.Column("event_id", sa.String(length=36), primary_key=True),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("ticket_id", sa.String(length=32), sa.ForeignKey("support_tickets.ticket_id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_user_id", sa.String(length=36), nullable=False),
        sa.Column("event_type", sa.String(length=24), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_ticket_status_events_tenant_id", "ticket_status_events", ["tenant_id"])
    op.create_index("ix_ticket_status_events_ticket_id", "ticket_status_events", ["ticket_id"])
    op.create_index(
        "ix_ticket_status_events_tenant_ticket_created",
        "ticket_status_events", ["tenant_id", "ticket_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_ticket_status_events_tenant_ticket_created", table_name="ticket_status_events")
    op.drop_index("ix_ticket_status_events_ticket_id", table_name="ticket_status_events")
    op.drop_index("ix_ticket_status_events_tenant_id", table_name="ticket_status_events")
    op.drop_table("ticket_status_events")
