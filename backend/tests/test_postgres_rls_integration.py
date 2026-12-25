"""Live PostgreSQL RLS tests. Enabled only when POSTGRES_RLS_TEST_URL is set."""
import os
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError

ADMIN_URL = os.getenv("POSTGRES_RLS_TEST_URL")
pytestmark = pytest.mark.skipif(not ADMIN_URL, reason="POSTGRES_RLS_TEST_URL is not configured")


def test_postgresql_rls_policies_and_tenant_isolation():
    admin_engine = create_engine(ADMIN_URL, future=True)
    role_name = "ai_support_rls_test"
    role_password = "rls-test-password-only"
    with admin_engine.begin() as conn:
        conn.execute(text(f"""
            DO $$ BEGIN
                IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role_name}') THEN
                    CREATE ROLE {role_name} LOGIN PASSWORD '{role_password}' NOSUPERUSER NOBYPASSRLS;
                END IF;
            END $$;
        """))
        conn.execute(text(f"ALTER ROLE {role_name} WITH LOGIN PASSWORD '{role_password}' NOSUPERUSER NOBYPASSRLS"))
        conn.execute(text(f"GRANT USAGE ON SCHEMA public TO {role_name}"))
        conn.execute(text(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role_name}"))
        conn.execute(text(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role_name}"))
        # Audit history is append-only for the runtime role, even if tenant RLS is bypassed.
        conn.execute(text(f"REVOKE UPDATE, DELETE, TRUNCATE ON TABLE review_audit_events FROM {role_name}"))
        conn.execute(text(f"GRANT SELECT, INSERT ON TABLE review_audit_events TO {role_name}"))

        protected = conn.execute(text("""
            SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public'
              AND c.relname IN (
                'knowledge_sources', 'knowledge_chunks', 'knowledge_embeddings',
                'answer_drafts', 'review_audit_events', 'support_tickets', 'ticket_status_events'
              )
        """)).all()
        assert len(protected) == 7
        assert all(row.relrowsecurity and row.relforcerowsecurity for row in protected)

        ticket_a = "TKT-" + uuid.uuid4().hex[:12].upper()
        ticket_b = "TKT-" + uuid.uuid4().hex[:12].upper()
        for ticket_id, tenant in ((ticket_a, "tenant-a"), (ticket_b, "tenant-b")):
            conn.execute(text("""
                INSERT INTO support_tickets
                (ticket_id, tenant_id, subject, description, source, status,
                 human_approval_required, created_at, updated_at)
                VALUES (:id, :tenant, 'RLS test ticket', 'Synthetic isolation test ticket body',
                        'manual', 'received', true, now(), now())
            """), {"id": ticket_id, "tenant": tenant})

        for ticket_id, tenant in ((ticket_a, "tenant-a"), (ticket_b, "tenant-b")):
            conn.execute(text("""
                INSERT INTO ticket_status_events
                (event_id, tenant_id, ticket_id, actor_user_id, event_type,
                 previous_status, new_status, reason, created_at)
                VALUES (:event, :tenant, :ticket, :actor, 'created', NULL,
                        'received', NULL, now())
            """), {
                "event": str(uuid.uuid4()), "tenant": tenant, "ticket": ticket_id,
                "actor": str(uuid.uuid4()),
            })

        source_a = str(uuid.uuid4())
        source_b = str(uuid.uuid4())
        for source_id, tenant in ((source_a, "tenant-a"), (source_b, "tenant-b")):
            conn.execute(text("""
                INSERT INTO knowledge_sources
                (id, tenant_id, source_name, source_type, source_sha256, version,
                 extracted_characters, status, uploaded_at)
                VALUES (:id, :tenant, 'rls-test.txt', 'txt', :sha, 1, 1, 'active', now())
            """), {"id": source_id, "tenant": tenant, "sha": uuid.uuid4().hex})

    runtime_url = make_url(ADMIN_URL).set(username=role_name, password=role_password)
    runtime_engine = create_engine(runtime_url, future=True)
    try:
        with runtime_engine.connect() as conn:
            assert conn.execute(text("SELECT has_table_privilege(current_user, 'review_audit_events', 'SELECT')")).scalar()
            assert conn.execute(text("SELECT has_table_privilege(current_user, 'review_audit_events', 'INSERT')")).scalar()
            assert not conn.execute(text("SELECT has_table_privilege(current_user, 'review_audit_events', 'UPDATE')")).scalar()
            assert not conn.execute(text("SELECT has_table_privilege(current_user, 'review_audit_events', 'DELETE')")).scalar()
            assert not conn.execute(text("SELECT has_table_privilege(current_user, 'review_audit_events', 'TRUNCATE')")).scalar()

        with runtime_engine.begin() as conn:
            conn.execute(text("SELECT set_config('app.current_tenant_id', 'tenant-a', true)"))
            visible = conn.execute(text("SELECT tenant_id FROM knowledge_sources ORDER BY tenant_id")).scalars().all()
            assert visible == ["tenant-a"]
            visible_tickets = conn.execute(text("SELECT tenant_id FROM support_tickets")).scalars().all()
            assert visible_tickets == ["tenant-a"]
            visible_events = conn.execute(text("SELECT tenant_id FROM ticket_status_events")).scalars().all()
            assert visible_events == ["tenant-a"]

        with pytest.raises(DBAPIError):
            with runtime_engine.begin() as conn:
                conn.execute(text("SELECT set_config('app.current_tenant_id', 'tenant-a', true)"))
                conn.execute(text("""
                    INSERT INTO support_tickets
                    (ticket_id, tenant_id, subject, description, source, status,
                     human_approval_required, created_at, updated_at)
                    VALUES (:id, 'tenant-b', 'Blocked tenant ticket', 'RLS insert should fail',
                            'manual', 'received', true, now(), now())
                """), {"id": "TKT-" + uuid.uuid4().hex[:12].upper()})

        with pytest.raises(DBAPIError):
            with runtime_engine.begin() as conn:
                conn.execute(text("SELECT set_config('app.current_tenant_id', 'tenant-a', true)"))
                conn.execute(text("""
                    INSERT INTO ticket_status_events
                    (event_id, tenant_id, ticket_id, actor_user_id, event_type,
                     previous_status, new_status, reason, created_at)
                    VALUES (:event, 'tenant-b', :ticket, :actor, 'status_changed',
                            'received', 'validated', NULL, now())
                """), {
                    "event": str(uuid.uuid4()), "ticket": ticket_a, "actor": str(uuid.uuid4()),
                })
    finally:
        runtime_engine.dispose()
        admin_engine.dispose()
