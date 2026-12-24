"""Create the original application schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-22

This baseline is intentionally frozen to the tables present when it was authored.
New models must be introduced by follow-on explicit Alembic revisions.
"""
from alembic import op

from app.core.database import Base
from app.models import KnowledgeChunkRecord, KnowledgeSource, KnowledgeEmbedding
from app.models.identity import RevokedAccessToken, UserAccount, UserInvitation
from app.models.review import AnswerDraftRecord, ReviewAuditEvent

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None

INITIAL_TABLES = (
    "knowledge_sources",
    "knowledge_chunks",
    "knowledge_embeddings",
    "user_accounts",
    "user_invitations",
    "revoked_access_tokens",
    "answer_drafts",
    "review_audit_events",
)


def upgrade() -> None:
    Base.metadata.create_all(
        bind=op.get_bind(),
        tables=[Base.metadata.tables[name] for name in INITIAL_TABLES],
    )


def downgrade() -> None:
    Base.metadata.drop_all(
        bind=op.get_bind(),
        tables=[Base.metadata.tables[name] for name in reversed(INITIAL_TABLES)],
    )
