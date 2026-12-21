# Engineering Project Log

## Project configuration
- Product: AI Support Intelligence & Resolution System
- Customer scenario: SaaS company
- Benchmark target: 1,000 synthetic tickets
- Response policy: human approval before sending
- Cost policy: free/open-source first

## Milestone 1: Foundation
Status: Implemented in the starter package. Automated tests passed in the local build environment (7 tests). Re-run in your development environment and CI.
Deliverables: FastAPI foundation, ticket validation and local storage, tests, dataset generator, documentation.

## Milestone 2: Knowledge ingestion preview
Status: Implemented in repository; test execution not yet independently verified.
Deliverables:
- PDF, DOCX and UTF-8 TXT parsing from in-memory uploads.
- Extension/signature validation and 10 MiB request-file limit.
- DOCX archive entry-count and expanded-size checks.
- SHA-256 source fingerprint and generated source ID.
- Deterministic 1,000-character chunks with 150-character overlap and character offsets.
- Preview endpoint at POST /api/v1/knowledge/preview.
Limitations:
- No persistence, indexing, embeddings or OCR.
- Scanned/image-only PDFs may return no extractable text.
- Uploads and parsed text are not stored after the request.

## Engineering log template
For every milestone, record date, commit, problem, hypothesis, implementation, test command/result, baseline, experiment, measured result, trade-offs, known limitations and next action.

## Metric integrity
Only measured values from recorded test runs may be presented as achievements on a CV. Synthetic benchmark results must be identified as synthetic.
