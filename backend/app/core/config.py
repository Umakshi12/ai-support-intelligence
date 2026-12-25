import os

from dotenv import load_dotenv
from pydantic import BaseModel

# Load local backend/.env before database, auth and provider modules read os.environ.
load_dotenv()


class Settings(BaseModel):
    app_name: str = "AI Support Intelligence"
    version: str = "0.9.0"
    environment: str = os.getenv("APP_ENV", "development")


settings = Settings()



def validate_runtime_config() -> None:
    """Fail fast on unsafe production defaults before serving requests."""
    if settings.environment.strip().lower() not in {"production", "prod"}:
        return

    if len(os.getenv("AUTH_SECRET_KEY", "")) < 32:
        raise RuntimeError("AUTH_SECRET_KEY must contain at least 32 characters in production.")
    if not os.getenv("REDIS_URL", "").strip():
        raise RuntimeError("REDIS_URL is required in production for shared authentication throttling.")
    auto_create = os.getenv("AUTO_CREATE_SCHEMA", "true").strip().lower()
    if auto_create in {"1", "true", "yes", "on"}:
        raise RuntimeError("AUTO_CREATE_SCHEMA must be false in production; apply Alembic migrations before startup.")

    database_url = (os.getenv("APP_DATABASE_URL") or os.getenv("DATABASE_URL") or "").strip().lower()
    if not database_url.startswith(("postgresql://", "postgresql+psycopg://", "postgres://")):
        raise RuntimeError("APP_DATABASE_URL or DATABASE_URL must point to PostgreSQL in production.")
