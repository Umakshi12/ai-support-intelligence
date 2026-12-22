"""Create the initial application schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-22

The first migration delegates DDL to the SQLAlchemy metadata so the initial
baseline stays aligned with the model definitions across SQLite and PostgreSQL.
Future schema changes must use explicit Alembic operations in new revisions.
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


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
