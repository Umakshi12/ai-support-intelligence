"""Add and backfill per-draft review audit hash chains.

Revision ID: 0009_review_audit_hash_chain
Revises: 0008_user_auth_version
"""
import hashlib
import json
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa

revision = "0009_review_audit_hash_chain"
down_revision = "0008_user_auth_version"
branch_labels = None
depends_on = None


def _timestamp(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("review_audit_events")}
    if "previous_event_hash" not in columns:
        op.add_column("review_audit_events", sa.Column("previous_event_hash", sa.String(length=64), nullable=True))
    if "event_hash" not in columns:
        op.add_column("review_audit_events", sa.Column("event_hash", sa.String(length=64), nullable=True))

    inspector = sa.inspect(bind)
    indexes = {index["name"] for index in inspector.get_indexes("review_audit_events")}
    if "ix_review_audit_events_event_hash" not in indexes:
        op.create_index("ix_review_audit_events_event_hash", "review_audit_events", ["event_hash"])

    # Revision 0002 forces RLS on this table. Migration-time backfill must
    # see every tenant, so temporarily disable RLS inside this transaction
    # and restore ENABLE + FORCE before the migration commits.
    is_postgresql = bind.dialect.name == "postgresql"
    if is_postgresql:
        op.execute("ALTER TABLE review_audit_events DISABLE ROW LEVEL SECURITY")

    table = sa.Table("review_audit_events", sa.MetaData(), autoload_with=bind)
    rows = bind.execute(
        sa.select(table).order_by(table.c.draft_id, table.c.created_at, table.c.id)
    ).mappings().all()
    previous_by_draft = {}
    for row in rows:
        previous = previous_by_draft.get(row["draft_id"])
        payload = {
            "id": row["id"],
            "tenant_id": row["tenant_id"],
            "draft_id": row["draft_id"],
            "actor_user_id": row["actor_user_id"],
            "event_type": row["event_type"],
            "previous_status": row["previous_status"],
            "new_status": row["new_status"],
            "previous_content_sha256": row["previous_content_sha256"],
            "new_content_sha256": row["new_content_sha256"],
            "content_snapshot": row["content_snapshot"],
            "event_metadata": row["event_metadata"] or {},
            "created_at": _timestamp(row["created_at"]),
            "previous_event_hash": previous,
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        bind.execute(
            table.update().where(table.c.id == row["id"]).values(
                previous_event_hash=previous,
                event_hash=digest,
            )
        )
        previous_by_draft[row["draft_id"]] = digest

    if is_postgresql:
        op.execute("ALTER TABLE review_audit_events ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE review_audit_events FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    indexes = {index["name"] for index in inspector.get_indexes("review_audit_events")}
    if "ix_review_audit_events_event_hash" in indexes:
        op.drop_index("ix_review_audit_events_event_hash", table_name="review_audit_events")
    columns = {column["name"] for column in sa.inspect(bind).get_columns("review_audit_events")}
    if "event_hash" in columns:
        op.drop_column("review_audit_events", "event_hash")
    if "previous_event_hash" in columns:
        op.drop_column("review_audit_events", "previous_event_hash")
