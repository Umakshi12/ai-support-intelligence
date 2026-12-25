"""Apply runtime-only privileges after Alembic migrations.

The migration owner remains separate from the API runtime role. The API role
can append/read review audit events but cannot update, delete or truncate them.
"""
import os
import re

from sqlalchemy import create_engine, text


def main() -> None:
    database_url = os.environ["DATABASE_URL"]
    role = os.environ["APP_DB_USER"]
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", role):
        raise ValueError("APP_DB_USER must be a simple PostgreSQL role name")

    engine = create_engine(database_url, future=True)
    try:
        preparer = engine.dialect.identifier_preparer
        quoted_role = preparer.quote(role)
        with engine.begin() as connection:
            connection.execute(text(
                f"REVOKE UPDATE, DELETE, TRUNCATE ON TABLE review_audit_events FROM {quoted_role}"
            ))
            checks = connection.execute(text("""
                SELECT
                  has_table_privilege(:role, 'review_audit_events', 'SELECT'),
                  has_table_privilege(:role, 'review_audit_events', 'INSERT'),
                  has_table_privilege(:role, 'review_audit_events', 'UPDATE'),
                  has_table_privilege(:role, 'review_audit_events', 'DELETE'),
                  has_table_privilege(:role, 'review_audit_events', 'TRUNCATE')
            """), {"role": role}).one()
            if tuple(checks) != (True, True, False, False, False):
                raise RuntimeError("Runtime audit-table privileges are not append-only")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
