"""Safe, deterministic document parsing and chunking for the knowledge base."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from uuid import uuid4
import zipfile

from docx import Document
from fastapi import HTTPException, UploadFile
from pypdf import PdfReader

from app.schemas.knowledge import KnowledgeChunk, KnowledgePreviewResponse

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_DOCX_ENTRIES = 2_000
MAX_DOCX_EXPANDED_BYTES = 40 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
CHUNK_SIZE = 1_000
CHUNK_OVERLAP = 150


def _extract_text(filename: str, raw: bytes) -> tuple[str, str]:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported file type. Upload PDF, DOCX or TXT.")

    if not raw:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
        if suffix == ".txt":
            text = raw.decode("utf-8-sig")
            source_type = "txt"
        elif suffix == ".pdf":
            if not raw.startswith(b"%PDF-"):
                raise HTTPException(status_code=400, detail="The file does not have a valid PDF signature.")
            reader = PdfReader(BytesIO(raw), strict=True)
            if reader.is_encrypted:
                raise HTTPException(status_code=400, detail="Encrypted PDFs are not supported.")
            pages = []
            for page in reader.pages:
                pages.append(page.extract_text() or "")
            text = "\n\n".join(pages)
            source_type = "pdf"
        else:
            if not raw.startswith(b"PK"):
                raise HTTPException(status_code=400, detail="The file does not have a valid DOCX container.")
            with zipfile.ZipFile(BytesIO(raw)) as archive:
                entries = archive.infolist()
                if len(entries) > MAX_DOCX_ENTRIES:
                    raise HTTPException(status_code=413, detail="DOCX contains too many archive entries.")
                expanded_size = sum(item.file_size for item in entries)
                if expanded_size > MAX_DOCX_EXPANDED_BYTES:
                    raise HTTPException(status_code=413, detail="DOCX expands beyond the permitted size.")
                if "word/document.xml" not in archive.namelist():
                    raise HTTPException(status_code=400, detail="DOCX document content is missing.")
            document = Document(BytesIO(raw))
            paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
            table_text = [
                " | ".join(cell.text.strip() for cell in row.cells)
                for table in document.tables
                for row in table.rows
            ]
            text = "\n".join(paragraphs + table_text)
            source_type = "docx"
    except HTTPException:
        raise
    except (UnicodeDecodeError, zipfile.BadZipFile, ValueError, OSError) as exc:
        raise HTTPException(status_code=400, detail="The uploaded document could not be parsed.") from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail="The uploaded document could not be parsed.") from exc

    normalized = "\n".join(line.rstrip() for line in text.replace("\x00", "").splitlines()).strip()
    if not normalized:
        raise HTTPException(status_code=422, detail="No extractable text was found in the document.")
    return normalized, source_type


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[tuple[str, int, int]]:
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Require chunk_size > overlap >= 0.")
    chunks = []
    start = 0
    length = len(text)
    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            boundary = text.rfind(" ", start + chunk_size // 2, end)
            if boundary > start:
                end = boundary
        piece = text[start:end].strip()
        if piece:
            left_trim = len(text[start:end]) - len(text[start:end].lstrip())
            right_trim = len(text[start:end].rstrip())
            chunks.append((piece, start + left_trim, start + right_trim))
        if end >= length:
            break
        next_start = max(start + 1, end - overlap)
        start = next_start
    return chunks


async def ingest_upload(upload: UploadFile) -> KnowledgePreviewResponse:
    filename = Path(upload.filename or "").name
    if not filename or Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported file type. Upload PDF, DOCX or TXT.")

    raw = await upload.read(MAX_FILE_BYTES + 1)
    if len(raw) > MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds the 10 MiB upload limit.")

    extracted, source_type = _extract_text(filename, raw)
    digest = sha256(raw).hexdigest()
    source_id = str(uuid4())
    chunks = [
        KnowledgeChunk(
            chunk_id=sha256(f"{digest}:{index}:{start}:{end}".encode()).hexdigest(),
            source_id=source_id,
            source_name=filename,
            source_type=source_type,
            source_sha256=digest,
            chunk_index=index,
            text=piece,
            char_start=start,
            char_end=end,
        )
        for index, (piece, start, end) in enumerate(chunk_text(extracted))
    ]
    return KnowledgePreviewResponse(
        source_id=source_id,
        source_name=filename,
        source_type=source_type,
        source_sha256=digest,
        uploaded_at=datetime.now(timezone.utc),
        extracted_characters=len(extracted),
        chunk_count=len(chunks),
        chunks=chunks,
    )
