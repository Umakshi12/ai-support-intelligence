import os
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

def _runtime_database_url() -> str:
    # Render provides the migration-owner URL only to the pre-deploy migration
    # process. The API derives a separate restricted runtime URL from the same
    # host/database plus a generated, non-owner role credential.
    explicit = os.getenv("APP_DATABASE_URL", "").strip()
    if explicit:
        return explicit
    migration_url = os.getenv("MIGRATION_DATABASE_URL", "").strip()
    runtime_user = os.getenv("APP_DB_USER", "").strip()
    runtime_password = os.getenv("APP_DB_PASSWORD", "")
    if migration_url and runtime_user and runtime_password:
        from sqlalchemy.engine import make_url
        return make_url(migration_url).set(
            username=runtime_user, password=runtime_password
        ).render_as_string(hide_password=False)
    return os.getenv("DATABASE_URL", "sqlite:///./knowledge.db")


DATABASE_URL = _runtime_database_url()
engine_options = {"connect_args": {"check_same_thread": False}} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, future=True, **engine_options)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def set_tenant_context(db: Session, tenant_id: str) -> None:
    """Set transaction-local tenant context consumed by PostgreSQL RLS policies.

    SQLite intentionally remains a no-op: application-level tenant filters and
    the existing SQLite integration suite continue to work unchanged.
    """
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
            {"tenant_id": tenant_id},
        )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
