from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def upload(tenant_id: str, content: bytes, filename: str = "guide.txt"):
    return client.post(
        "/api/v1/knowledge/sources",
        data={"tenant_id": tenant_id},
        files={"file": (filename, content, "text/plain")},
    )


def test_persists_source_and_chunks():
    tenant = "test-" + str(uuid4())
    response = upload(tenant, b"Account recovery steps are documented here.")
    assert response.status_code == 201
    body = response.json()
    assert body["tenant_id"] == tenant
    assert body["status"] == "active"
    assert body["version"] == 1
    assert body["chunk_count"] == 1

    fetched = client.get(f"/api/v1/knowledge/sources/{body['source_id']}", params={"tenant_id": tenant})
    assert fetched.status_code == 200
    assert fetched.json()["chunks"][0]["text"] == "Account recovery steps are documented here."


def test_duplicate_upload_is_idempotent():
    tenant = "test-" + str(uuid4())
    first = upload(tenant, b"Same content should not create duplicate source.")
    second = upload(tenant, b"Same content should not create duplicate source.")
    assert first.status_code == second.status_code == 201
    assert first.json()["source_id"] == second.json()["source_id"]


def test_new_content_with_same_filename_increments_version():
    tenant = "test-" + str(uuid4())
    first = upload(tenant, b"First version of the policy.", "policy.txt")
    second = upload(tenant, b"Second version of the policy.", "policy.txt")
    assert first.json()["version"] == 1
    assert second.json()["version"] == 2


def test_tenant_cannot_read_another_tenants_source():
    tenant_a = "test-" + str(uuid4())
    tenant_b = "test-" + str(uuid4())
    created = upload(tenant_a, b"Tenant A private internal guide.")
    source_id = created.json()["source_id"]
    response = client.get(f"/api/v1/knowledge/sources/{source_id}", params={"tenant_id": tenant_b})
    assert response.status_code == 404


def test_soft_delete_hides_source_and_allows_reactivation():
    tenant = "test-" + str(uuid4())
    content = b"Restore this source after soft deletion."
    created = upload(tenant, content)
    source_id = created.json()["source_id"]

    deleted = client.delete(f"/api/v1/knowledge/sources/{source_id}", params={"tenant_id": tenant})
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "deleted"

    hidden = client.get(f"/api/v1/knowledge/sources/{source_id}", params={"tenant_id": tenant})
    assert hidden.status_code == 404

    restored = upload(tenant, content)
    assert restored.json()["source_id"] == source_id
    assert restored.json()["status"] == "active"
