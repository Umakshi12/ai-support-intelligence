# Changelog

## 0.2.0 - Knowledge ingestion preview
- Added PDF, DOCX and UTF-8 TXT parsing from in-memory uploads.
- Added file extension/signature checks and a 10 MiB file-size limit.
- Added DOCX archive entry-count and expanded-size checks.
- Added SHA-256 source fingerprints and source metadata.
- Added deterministic text chunking with overlap and character offsets.
- Added POST /api/v1/knowledge/preview.
- Added knowledge-ingestion tests and updated README/API documentation.

Known limitations:
- Uploads are preview-only and are not persisted.
- No OCR, embeddings, vector search or LLM generation.
- Test execution for this GitHub revision has not yet been verified.
