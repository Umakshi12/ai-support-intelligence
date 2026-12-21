# Changelog

## 0.1.0 - Foundation
- Added FastAPI application and health endpoint.
- Added Pydantic ticket schemas and validation.
- Added local in-memory ticket create/read endpoints.
- Added tests for health, validation, create/read, invalid inputs and 404.
- Added deterministic 1,000-ticket synthetic dataset generator.
- Added PRD, architecture, evaluation and decision records.

Known limitations:
- In-memory storage resets on restart.
- No authentication or multi-tenant controls yet.
- No RAG or LLM inference yet.
- Dataset scenarios are synthetic templates and need richer human-reviewed diversity before using as a serious benchmark.
