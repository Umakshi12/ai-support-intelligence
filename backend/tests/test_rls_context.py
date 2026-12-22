from unittest.mock import Mock

from app.core.database import set_tenant_context


def test_sqlite_does_not_attempt_postgresql_rls_statement():
    session = Mock()
    session.get_bind.return_value.dialect.name = "sqlite"
    set_tenant_context(session, "tenant-a")
    session.execute.assert_not_called()


def test_postgresql_sets_transaction_local_tenant_context():
    session = Mock()
    session.get_bind.return_value.dialect.name = "postgresql"
    set_tenant_context(session, "tenant-a")
    session.execute.assert_called_once()
    statement, params = session.execute.call_args.args
    assert "set_config('app.current_tenant_id'" in str(statement)
    assert params == {"tenant_id": "tenant-a"}
