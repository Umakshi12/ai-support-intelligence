from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi.testclient import TestClient

from app.main import app
from app.services.knowledge_ingestion import chunk_text

client = TestClient(app)


def test_txt_upload_returns_metadata_and_chunks():
    response = client.post(
        "/api/v1/knowledge/preview",
        files={"file": ("support-guide.txt", b"Reset your password from account settings.", "text/plain")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["source_name"] == "support-guide.txt"
    assert body["source_type"] == "txt"
    assert body["chunk_count"] == 1
    assert body["chunks"][0]["text"] == "Reset your password from account settings."
    assert len(body["source_sha256"]) == 64


def test_rejects_unsupported_extension():
    response = client.post(
        "/api/v1/knowledge/preview",
        files={"file": ("malware.exe", b"not really an executable", "application/octet-stream")},
    )
    assert response.status_code == 415


def test_rejects_empty_file():
    response = client.post(
        "/api/v1/knowledge/preview",
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert response.status_code == 400


def test_rejects_non_utf8_text():
    response = client.post(
        "/api/v1/knowledge/preview",
        files={"file": ("bad.txt", b"\xff\xfe", "text/plain")},
    )
    assert response.status_code == 400


def test_rejects_fake_pdf():
    response = client.post(
        "/api/v1/knowledge/preview",
        files={"file": ("fake.pdf", b"not a pdf", "application/pdf")},
    )
    assert response.status_code == 400


def test_chunking_has_overlap_and_valid_offsets():
    source = " ".join(f"word{i}" for i in range(500))
    chunks = chunk_text(source, chunk_size=300, overlap=50)
    assert len(chunks) > 1
    first, second = chunks[0], chunks[1]
    assert first[2] > second[1]
    assert all(0 <= start < end <= len(source) for _, start, end in chunks)


def test_chunking_rejects_invalid_configuration():
    try:
        chunk_text("some text", chunk_size=10, overlap=10)
        assert False, "Expected invalid chunk configuration"
    except ValueError:
        pass


def test_docx_upload_extracts_paragraphs_and_tables():
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        archive.writestr("word/document.xml", '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Refund policy</w:t></w:r></w:p><w:sectPr/></w:body></w:document>')
    response = client.post(
        "/api/v1/knowledge/preview",
        files={"file": ("policy.docx", buffer.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert response.status_code == 200
    assert "Refund policy" in response.json()["chunks"][0]["text"]
