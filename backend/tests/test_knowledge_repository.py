from fastapi.testclient import TestClient


def upload(auth_context, content: bytes, filename: str = "guide.txt"):
    return auth_context["client"].post(
        "/api/v1/knowledge/sources",
        headers=auth_context["headers"],
        files={"file": (filename, content, "text/plain")},
    )


def test_persists_source_and_chunks(auth_context):
    client = auth_context["client"]
    response = upload(auth_context, b"Account recovery steps are documented here.")
    assert response.status_code == 201
    body = response.json()
    assert body["tenant_id"] == auth_context["tenant_id"]
    assert body["status"] == "active"
    assert body["version"] == 1
    assert body["chunk_count"] == 1

    fetched = client.get(
        f"/api/v1/knowledge/sources/{body['source_id']}",
        headers=auth_context["headers"],
    )
    assert fetched.status_code == 200
    assert fetched.json()["chunks"][0]["text"] == "Account recovery steps are documented here."


def test_duplicate_upload_is_idempotent(auth_context):
    first = upload(auth_context, b"Same content should not create duplicate source.")
    second = upload(auth_context, b"Same content should not create duplicate source.")
    assert first.status_code == second.status_code == 201
    assert first.json()["source_id"] == second.json()["source_id"]


def test_new_content_with_same_filename_increments_version(auth_context):
    first = upload(auth_context, b"First version of the policy.", "policy.txt")
    second = upload(auth_context, b"Second version of the policy.", "policy.txt")
    assert first.json()["version"] == 1
    assert second.json()["version"] == 2


def test_other_tenant_cannot_read_source(auth_context):
    client = auth_context["client"]
    source = upload(auth_context, b"Tenant A private internal guide.").json()
    other = TestClient(client.app)
    # A different signed-in account has a distinct tenant identity.
    import uuid
    tenant_b = "other-" + uuid.uuid4().hex
    email_b = "other-" + uuid.uuid4().hex + "@example.com"
    boot = other.post("/api/v1/auth/bootstrap", json={
        "bootstrap_token": "test-bootstrap-secret-value", "tenant_id": tenant_b,
        "email": email_b, "password": "another-long-password", "role": "admin"
    })
    assert boot.status_code == 201
    login = other.post("/api/v1/auth/login", json={"email": email_b, "password": "another-long-password"})
    headers_b = {"Authorization": "Bearer " + login.json()["access_token"]}
    response = other.get(f"/api/v1/knowledge/sources/{source['source_id']}", headers=headers_b)
    assert response.status_code == 404


def test_caller_cannot_select_another_tenant_with_query_parameter(auth_context):
    client = auth_context["client"]
    own = upload(auth_context, b"Only this tenant should see these records.").json()
    response = client.get(
        "/api/v1/knowledge/sources",
        params={"tenant_id": "attacker-selected-tenant"},
        headers=auth_context["headers"],
    )
    assert response.status_code == 200
    ids = [item["source_id"] for item in response.json()["items"]]
    assert own["source_id"] in ids
    assert all(item["tenant_id"] == auth_context["tenant_id"] for item in response.json()["items"])


def test_unauthenticated_knowledge_data_access_is_rejected(client):
    response = client.get("/api/v1/knowledge/sources")
    assert response.status_code == 401


def test_soft_delete_hides_source_and_allows_reactivation(auth_context):
    client = auth_context["client"]
    content = b"Restore this source after soft deletion."
    created = upload(auth_context, content).json()
    source_id = created["source_id"]

    deleted = client.delete(
        f"/api/v1/knowledge/sources/{source_id}", headers=auth_context["headers"]
    )
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "deleted"

    hidden = client.get(
        f"/api/v1/knowledge/sources/{source_id}", headers=auth_context["headers"]
    )
    assert hidden.status_code == 404

    restored = upload(auth_context, content)
    assert restored.json()["source_id"] == source_id
    assert restored.json()["status"] == "active"
