"""Add ticket priority and assignee fields and structured triage audit details.

Revision ID: 0007_ticket_triage
Revises: 0006_ticket_events_rls
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_ticket_triage"
down_revision = "0006_ticket_events_rls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("support_tickets", sa.Column("priority", sa.String(length=16), nullable=False, server_default="normal"))
    op.add_column("support_tickets", sa.Column("assignee_user_id", sa.String(length=36), nullable=True))
    op.create_index("ix_support_tickets_tenant_priority", "support_tickets", ["tenant_id", "priority"])
    op.create_index("ix_support_tickets_assignee_user_id", "support_tickets", ["assignee_user_id"])
    op.add_column("ticket_status_events", sa.Column("details_json", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("ticket_status_events", "details_json")
    op.drop_index("ix_support_tickets_assignee_user_id", table_name="support_tickets")
    op.drop_index("ix_support_tickets_tenant_priority", table_name="support_tickets")
    op.drop_column("support_tickets", "assignee_user_id")
    op.drop_column("support_tickets", "priority")
