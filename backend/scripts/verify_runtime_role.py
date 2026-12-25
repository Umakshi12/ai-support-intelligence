"""Verify the API is connected with the intended least-privilege PostgreSQL role."""
import os

from sqlalchemy import create_engine, text


def main() -> None:
    engine = create_engine(os.environ["DATABASE_URL"], future=True)
    try:
        with engine.connect() as connection:
            role = connection.execute(text("""
                SELECT current_user, rolsuper, rolbypassrls
                FROM pg_roles
                WHERE rolname = current_user
            """)).one()
            expected = os.environ["APP_DB_USER"]
            if role.current_user != expected or role.rolsuper or role.rolbypassrls:
                raise RuntimeError("API is not using the restricted non-superuser database role")

            privileges = connection.execute(text("""
                SELECT
                  has_table_privilege(current_user, 'review_audit_events', 'SELECT'),
                  has_table_privilege(current_user, 'review_audit_events', 'INSERT'),
                  has_table_privilege(current_user, 'review_audit_events', 'UPDATE'),
                  has_table_privilege(current_user, 'review_audit_events', 'DELETE'),
                  has_table_privilege(current_user, 'review_audit_events', 'TRUNCATE')
            """)).one()
            if tuple(privileges) != (True, True, False, False, False):
                raise RuntimeError("Audit table permissions are not append-only")
            print("Runtime database role verified: non-superuser, RLS-respecting, audit append-only.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
