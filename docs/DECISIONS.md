# Architecture Decision Records

## ADR-001: Modular monolith for initial implementation
Status: Accepted
Decision: Use one FastAPI application with explicit modules.
Reason: Easier local development and testing; split services only when operational needs justify it.

## ADR-002: Human approval is mandatory
Status: Accepted
Decision: AI-generated customer-facing responses are drafts only. A backend approval record is required before sending.
Reason: Prevent unreviewed or unsupported AI responses.

## ADR-003: Local-first AI stack
Status: Accepted
Decision: Start with open-source/local embeddings and model options.
Reason: User-selected zero/low-cost constraint and reproducible experiments.

## ADR-004: Synthetic benchmark data
Status: Accepted
Decision: Use generated fictional tickets for development and evaluation.
Reason: Avoid personal/customer data exposure and create repeatable tests.
