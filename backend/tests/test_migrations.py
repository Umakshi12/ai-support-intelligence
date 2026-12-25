import os
from pathlib import Path
import subprocess
import sys

from sqlalchemy import create_engine, inspect


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _run_alembic(database_url: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    env["AUTO_CREATE_SCHEMA"] = "false"
    return subprocess.run(
        [sys.executable, "-m", "alembic", *arguments],
        cwd=BACKEND_DIR,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def test_initial_migration_upgrade_check_and_downgrade(tmp_path):
    database_path = tmp_path / "migration-test.db"
    database_url = f"sqlite:///{database_path.as_posix()}"

    upgrade = _run_alembic(database_url, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stdout + upgrade.stderr

    engine = create_engine(database_url)
    try:
        table_names = set(inspect(engine).get_table_names())
        assert {
            "knowledge_sources", "knowledge_chunks", "knowledge_embeddings",
            "user_accounts", "user_invitations", "revoked_access_tokens", "password_reset_tokens",
            "answer_drafts", "review_audit_events", "support_tickets", "ticket_status_events", "alembic_version",
        }.issubset(table_names)
        ticket_columns = {column["name"] for column in inspect(engine).get_columns("support_tickets")}
        assert {"ticket_id", "tenant_id", "subject", "status", "human_approval_required", "created_at", "updated_at"}.issubset(ticket_columns)
    finally:
        engine.dispose()

    check = _run_alembic(database_url, "check")
    assert check.returncode == 0, check.stdout + check.stderr

    downgrade = _run_alembic(database_url, "downgrade", "base")
    assert downgrade.returncode == 0, downgrade.stdout + downgrade.stderr

    engine = create_engine(database_url)
    try:
        assert set(inspect(engine).get_table_names()) == {"alembic_version"}
    finally:
        engine.dispose()
