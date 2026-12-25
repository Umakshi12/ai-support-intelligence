"""Persist TOTP MFA enrollment and recovery state.
Revision ID: 0010_user_mfa
Revises: 0009_review_audit_hash_chain
"""
from alembic import op
import sqlalchemy as sa
revision = "0010_user_mfa"
down_revision = "0009_review_audit_hash_chain"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("user_accounts", sa.Column("mfa_enabled", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("user_accounts", sa.Column("mfa_secret_encrypted", sa.String(length=512), nullable=True))
    op.add_column("user_accounts", sa.Column("mfa_pending_secret_encrypted", sa.String(length=512), nullable=True))
    op.add_column("user_accounts", sa.Column("mfa_pending_expires_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("user_accounts", sa.Column("mfa_last_totp_counter", sa.Integer(), nullable=False, server_default="-1"))
    op.add_column("user_accounts", sa.Column("mfa_recovery_code_hashes", sa.JSON(), nullable=False, server_default=sa.text("'[]'")))
    op.alter_column("user_accounts", "mfa_enabled", server_default=None)
    op.alter_column("user_accounts", "mfa_last_totp_counter", server_default=None)
    op.alter_column("user_accounts", "mfa_recovery_code_hashes", server_default=None)

def downgrade():
    for column in ("mfa_recovery_code_hashes", "mfa_last_totp_counter", "mfa_pending_expires_at", "mfa_pending_secret_encrypted", "mfa_secret_encrypted", "mfa_enabled"):
        op.drop_column("user_accounts", column)
