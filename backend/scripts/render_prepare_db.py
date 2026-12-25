"""Provision a least-privilege Render runtime role using the managed DB owner URL.

The API never receives the migration-owner connection. Run both phases from a
trusted operator machine around the Alembic migration command.
"""
import argparse
import os
import sys

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=("before", "after"), required=True)
    args = parser.parse_args()

    owner_url = os.getenv("MIGRATION_DATABASE_URL", "").strip()
    role = os.getenv("APP_DB_USER", "ai_support_runtime").strip()
    password = os.getenv("APP_DB_PASSWORD", "")
    if not owner_url or not role or not password:
        print("MIGRATION_DATABASE_URL, APP_DB_USER and APP_DB_PASSWORD are required", file=sys.stderr)
        return 2
    if len(password) < 32:
        print("APP_DB_PASSWORD must contain at least 32 characters", file=sys.stderr)
        return 2
    if role == make_url(owner_url).username:
        print("Runtime role must differ from the migration-owner role", file=sys.stderr)
        return 2

    parsed = make_url(owner_url)
    with psycopg.connect(owner_url) as connection:
        with connection.cursor() as cursor:
            if args.phase == "before":
                cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
                if cursor.fetchone() is None:
                    cursor.execute(
                        sql.SQL(
                            "CREATE ROLE {} WITH LOGIN NOSUPERUSER NOCREATEDB "
                            "NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS PASSWORD {}"
                        ).format(sql.Identifier(role), sql.Literal(password))
                    )
                cursor.execute(
                    sql.SQL(
                        "ALTER ROLE {} WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                        "NOINHERIT NOREPLICATION NOBYPASSRLS PASSWORD {}"
                    ).format(sql.Identifier(role), sql.Literal(password))
                )
                cursor.execute(
                    sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                        sql.Identifier(parsed.database), sql.Identifier(role)
                    )
                )
                cursor.execute(
                    sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(sql.Identifier(role))
                )
            else:
                cursor.execute(
                    sql.SQL("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {}").format(
                        sql.Identifier(role)
                    )
                )
                cursor.execute(
                    sql.SQL("REVOKE UPDATE, DELETE, TRUNCATE ON TABLE public.review_audit_events FROM {}").format(
                        sql.Identifier(role)
                    )
                )
                cursor.execute(
                    sql.SQL("REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLE public.alembic_version FROM {}").format(
                        sql.Identifier(role)
                    )
                )
                cursor.execute(
                    sql.SQL("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}").format(
                        sql.Identifier(role)
                    )
                )
                owner = parsed.username
                cursor.execute(
                    sql.SQL(
                        "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA public "
                        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {}"
                    ).format(sql.Identifier(owner), sql.Identifier(role))
                )
                cursor.execute(
                    sql.SQL(
                        "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA public "
                        "GRANT USAGE, SELECT ON SEQUENCES TO {}"
                    ).format(sql.Identifier(owner), sql.Identifier(role))
                )
                cursor.execute(
                    "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = %s",
                    (role,),
                )
                flags = cursor.fetchone()
                if not flags or flags[0] or flags[1]:
                    raise RuntimeError("Runtime database role must be neither SUPERUSER nor BYPASSRLS")
                cursor.execute(
                    "SELECT has_table_privilege(%s, 'public.review_audit_events', 'UPDATE')",
                    (role,),
                )
                if cursor.fetchone()[0]:
                    raise RuntimeError("Runtime role unexpectedly retains UPDATE on review_audit_events")
                cursor.execute(
                    "SELECT has_table_privilege(%s, 'public.alembic_version', 'UPDATE') "
                    "OR has_table_privilege(%s, 'public.alembic_version', 'INSERT')",
                    (role, role),
                )
                if cursor.fetchone()[0]:
                    raise RuntimeError("Runtime role must not modify Alembic migration history")
        connection.commit()
    print(f"Render database role phase '{args.phase}' completed for role {role}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
