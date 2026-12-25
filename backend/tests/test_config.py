import pytest

from app.core.config import settings, validate_runtime_config


def test_development_runtime_allows_local_defaults(monkeypatch):
    monkeypatch.setattr(settings, "environment", "development")
    monkeypatch.delenv("AUTH_SECRET_KEY", raising=False)
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.delenv("AUTO_CREATE_SCHEMA", raising=False)
    validate_runtime_config()


@pytest.mark.parametrize(
    ("secret", "redis_url", "auto_create", "message"),
    [
        ("short", "redis://localhost:6379/0", "false", "AUTH_SECRET_KEY"),
        ("x" * 40, "", "false", "REDIS_URL"),
        ("x" * 40, "redis://localhost:6379/0", "true", "AUTO_CREATE_SCHEMA"),
    ],
)
def test_production_runtime_rejects_unsafe_defaults(
    monkeypatch, secret, redis_url, auto_create, message
):
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setenv("AUTH_SECRET_KEY", secret)
    monkeypatch.setenv("REDIS_URL", redis_url)
    monkeypatch.setenv("AUTO_CREATE_SCHEMA", auto_create)

    with pytest.raises(RuntimeError, match=message):
        validate_runtime_config()


def test_production_runtime_rejects_missing_or_sqlite_database(monkeypatch):
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setenv("AUTH_SECRET_KEY", "s" * 64)
    monkeypatch.setenv("REDIS_URL", "redis://redis:6379/0")
    monkeypatch.setenv("AUTO_CREATE_SCHEMA", "false")
    monkeypatch.delenv("APP_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        validate_runtime_config()
    monkeypatch.setenv("APP_DATABASE_URL", "sqlite:///tmp/not-for-production.db")
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        validate_runtime_config()


def test_production_runtime_accepts_required_security_configuration(monkeypatch):
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setenv("AUTH_SECRET_KEY", "s" * 64)
    monkeypatch.setenv("REDIS_URL", "redis://redis:6379/0")
    monkeypatch.setenv("AUTO_CREATE_SCHEMA", "false")
    monkeypatch.setenv("APP_DATABASE_URL", "postgresql+psycopg://app:secret@db:5432/support")
    validate_runtime_config()
