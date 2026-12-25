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
    # The frozen baseline migration builds tables from current ORM metadata.
    # On a fresh database these columns can already exist; older deployed
    # schemas need the additive changes below.
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("user_accounts")}
    additions = [
        ("mfa_enabled", sa.Column("mfa_enabled", sa.Boolean(), nullable=False, server_default=sa.false())),
        ("mfa_secret_encrypted", sa.Column("mfa_secret_encrypted", sa.String(length=512), nullable=True)),
        ("mfa_pending_secret_encrypted", sa.Column("mfa_pending_secret_encrypted", sa.String(length=512), nullable=True)),
        ("mfa_pending_expires_at", sa.Column("mfa_pending_expires_at", sa.DateTime(timezone=True), nullable=True)),
        ("mfa_last_totp_counter", sa.Column("mfa_last_totp_counter", sa.Integer(), nullable=False, server_default="-1")),
        ("mfa_recovery_code_hashes", sa.Column("mfa_recovery_code_hashes", sa.JSON(), nullable=False, server_default=sa.text("'[]'"))),
    ]
    for name, column in additions:
        if name not in existing:
            op.add_column("user_accounts", column)


def downgrade():
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("user_accounts")}
    for name in ("mfa_recovery_code_hashes", "mfa_last_totp_counter", "mfa_pending_expires_at", "mfa_pending_secret_encrypted", "mfa_secret_encrypted", "mfa_enabled"):
        if name in existing:
            op.drop_column("user_accounts", name)
