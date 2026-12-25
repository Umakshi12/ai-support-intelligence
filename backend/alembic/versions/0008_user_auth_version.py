"""Add a per-user authentication version for global session revocation.

Revision ID: 0008_user_auth_version
Revises: 0007_ticket_triage
"""
from alembic import op
import sqlalchemy as sa

revision = "0008_user_auth_version"
down_revision = "0007_ticket_triage"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "user_accounts",
        sa.Column("auth_version", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )


def downgrade() -> None:
    op.drop_column("user_accounts", "auth_version")
