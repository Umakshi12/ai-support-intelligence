# Architecture

## Current milestone
A modular FastAPI application with Pydantic schemas and a temporary in-memory repository. This is a development foundation only.

## Target architecture
- Next.js + TypeScript: ticket inbox, ticket detail, reviewer workspace and analytics.
- FastAPI: API boundary, validation, workflow orchestration and domain services.
- PostgreSQL: durable tickets, users, documents, review decisions and audit events.
- pgvector: document embeddings and similarity search.
- Local embedding model: minimize recurring API cost.
- Configurable local LLM: response generation experiments; model must be replaceable.
- Redis: background ingestion and evaluation jobs when needed.

## Request flow
Ticket intake -> validation -> classification -> retrieval -> grounded draft -> quality gate -> human review -> approved response record.

## Trust boundaries
- Customer text and uploaded documents are untrusted input.
- Retrieved text is evidence, not executable instruction.
- Model output is untrusted until validated and reviewed.
- The backend must reject any send action without a valid approval record.

## Decisions
1. Modular monolith first: lower operational overhead while boundaries remain explicit.
2. PostgreSQL + pgvector: one primary data platform for relational and vector data.
3. Human approval by default: safer and aligned with product requirements.
4. Local-first model experiments: control cost and avoid provider lock-in.
5. Separate evaluation data: prevent test-set leakage into prompt or retrieval tuning.
