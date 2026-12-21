def valid_payload():
    return {
        "subject": "Unable to access my account",
        "description": "I reset my password but I am still unable to log in.",
        "source": "manual",
    }


def test_validate_ticket(client):
    response = client.post("/api/v1/tickets/validate", json=valid_payload())
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "validated"
    assert body["human_approval_required"] is True
    assert body["ticket_id"].startswith("TKT-")


def test_create_and_get_ticket(client):
    created = client.post("/api/v1/tickets", json=valid_payload())
    assert created.status_code == 201
    ticket_id = created.json()["ticket_id"]
    fetched = client.get(f"/api/v1/tickets/{ticket_id}")
    assert fetched.status_code == 200
    assert fetched.json()["ticket_id"] == ticket_id


def test_invalid_short_subject_returns_422(client):
    payload = valid_payload()
    payload["subject"] = "No"
    response = client.post("/api/v1/tickets/validate", json=payload)
    assert response.status_code == 422


def test_unknown_source_returns_422(client):
    payload = valid_payload()
    payload["source"] = "whatsapp"
    response = client.post("/api/v1/tickets", json=payload)
    assert response.status_code == 422


def test_extra_fields_are_rejected(client):
    payload = valid_payload()
    payload["priority"] = "urgent"
    response = client.post("/api/v1/tickets/validate", json=payload)
    assert response.status_code == 422


def test_unknown_ticket_returns_404(client):
    response = client.get("/api/v1/tickets/TKT-DOES-NOT-EXIST")
    assert response.status_code == 404
