import os
from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

def _normalize_postgres_url(value: str) -> str:
    from sqlalchemy.engine import make_url

    if value.startswith("postgres://"):
        value = "postgresql://" + value[len("postgres://"):]
    parsed = make_url(value)
    if parsed.drivername == "postgresql":
        parsed = parsed.set(drivername="postgresql+psycopg")
    return parsed.render_as_string(hide_password=False)


def _runtime_database_url() -> str:
    # Deployments may provide a restricted runtime URL explicitly. Never set
    # the migration-owner URL in the API service environment.
    explicit = os.getenv("APP_DATABASE_URL", "").strip()
    if explicit:
        return _normalize_postgres_url(explicit)
    migration_url = os.getenv("MIGRATION_DATABASE_URL", "").strip()
    runtime_user = os.getenv("APP_DB_USER", "").strip()
    runtime_password = os.getenv("APP_DB_PASSWORD", "")
    if migration_url and runtime_user and runtime_password:
        from sqlalchemy.engine import make_url
        return make_url(migration_url).set(
            drivername="postgresql+psycopg",
            username=runtime_user,
            password=runtime_password,
        ).render_as_string(hide_password=False)
    configured = os.getenv("DATABASE_URL", "sqlite:///./knowledge.db")
    return _normalize_postgres_url(configured) if configured.startswith(("postgres://", "postgresql://")) else configured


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
