# Changelog

## 0.3.0 - Knowledge persistence and lifecycle
- Added SQLAlchemy source and chunk models.
- Added SQLite local database default and PostgreSQL connection support.
- Added persistent source upload and tenant-scoped list/read operations.
- Added content-hash idempotency and filename-based version increments.
- Added soft deletion and reactivation for identical content.
- Scoped chunk identifiers by tenant.
- Added persistence lifecycle tests.
- Updated README, architecture and engineering records.

Known limitations:
- Tenant ID is supplied by the caller until authentication is implemented; it is not a security boundary.
- No Alembic migrations, retention policy, backups, OCR, embeddings or vector retrieval.
- Tests for this GitHub revision have not yet been independently verified.
