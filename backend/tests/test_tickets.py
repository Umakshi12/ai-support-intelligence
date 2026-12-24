def valid_payload():
    return {"subject":"Unable to access my account","description":"I reset my password but I am still unable to log in.","source":"manual"}


def test_validate_ticket(auth_context):
    response=auth_context["client"].post("/api/v1/tickets/validate",headers=auth_context["headers"],json=valid_payload())
    assert response.status_code==200
    body=response.json()
    assert body["status"]=="validated" and body["human_approval_required"] is True
    assert body["ticket_id"].startswith("TKT-")


def test_create_and_get_ticket(auth_context):
    client=auth_context["client"]
    created=client.post("/api/v1/tickets",headers=auth_context["headers"],json=valid_payload())
    assert created.status_code==201
    ticket_id=created.json()["ticket_id"]
    fetched=client.get(f"/api/v1/tickets/{ticket_id}",headers=auth_context["headers"])
    assert fetched.status_code==200 and fetched.json()["ticket_id"]==ticket_id
    assert fetched.json()["human_approval_required"] is True
    listed=client.get("/api/v1/tickets",headers=auth_context["headers"])
    assert listed.status_code==200
    assert any(item["ticket_id"]==ticket_id for item in listed.json()["items"])


def test_ticket_is_not_visible_to_another_tenant(auth_context):
    client=auth_context["client"]
    created=client.post("/api/v1/tickets",headers=auth_context["headers"],json=valid_payload())
    ticket_id=created.json()["ticket_id"]
    import uuid
    tenant_b="ticket-other-"+uuid.uuid4().hex
    email_b="ticket-"+uuid.uuid4().hex+"@example.com"
    client.post("/api/v1/auth/bootstrap",json={"bootstrap_token":"test-bootstrap-secret-value","tenant_id":tenant_b,"email":email_b,"password":"another-long-password","role":"admin"})
    token_b=client.post("/api/v1/auth/login",json={"email":email_b,"password":"another-long-password"}).json()["access_token"]
    response=client.get(f"/api/v1/tickets/{ticket_id}",headers={"Authorization":"Bearer "+token_b})
    assert response.status_code==404


def test_unauthenticated_ticket_access_is_rejected(client):
    assert client.post("/api/v1/tickets",json=valid_payload()).status_code==401
    assert client.get("/api/v1/tickets/TKT-DOES-NOT-EXIST").status_code==401


def test_invalid_short_subject_returns_422(auth_context):
    payload=valid_payload(); payload["subject"]="No"
    response=auth_context["client"].post("/api/v1/tickets/validate",headers=auth_context["headers"],json=payload)
    assert response.status_code==422


def test_unknown_source_returns_422(auth_context):
    payload=valid_payload(); payload["source"]="whatsapp"
    response=auth_context["client"].post("/api/v1/tickets",headers=auth_context["headers"],json=payload)
    assert response.status_code==422


def test_extra_fields_are_rejected(auth_context):
    payload=valid_payload(); payload["priority"]="urgent"
    response=auth_context["client"].post("/api/v1/tickets/validate",headers=auth_context["headers"],json=payload)
    assert response.status_code==422


def test_ticket_lifecycle_enforces_valid_transitions(auth_context):
    client=auth_context["client"]
    headers=auth_context["headers"]
    created=client.post("/api/v1/tickets",headers=headers,json=valid_payload())
    ticket_id=created.json()["ticket_id"]

    validated=client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=headers,
        json={"status":"validated","reason":"Identity verified by support."},
    )
    assert validated.status_code==200
    assert validated.json()["status"]=="validated"

    queued=client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=headers,
        json={"status":"queued_for_analysis","reason":"Ready for triage."},
    )
    assert queued.status_code==200
    assert queued.json()["status"]=="queued_for_analysis"

    invalid=client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=headers,
        json={"status":"approved"},
    )
    assert invalid.status_code==409

    history=client.get(f"/api/v1/tickets/{ticket_id}/events",headers=headers)
    assert history.status_code==200
    events=history.json()["items"]
    assert [event["new_status"] for event in events]==["received","validated","queued_for_analysis"]
    assert events[1]["reason"]=="Identity verified by support."
    assert events[2]["previous_status"]=="validated"


def test_ticket_list_is_tenant_scoped(auth_context):
    client=auth_context["client"]
    headers=auth_context["headers"]
    created=client.post("/api/v1/tickets",headers=headers,json=valid_payload())
    ticket_id=created.json()["ticket_id"]

    import uuid
    tenant_b="ticket-list-other-"+uuid.uuid4().hex
    email_b="ticket-list-"+uuid.uuid4().hex+"@example.com"
    client.post("/api/v1/auth/bootstrap",json={
        "bootstrap_token":"test-bootstrap-secret-value",
        "tenant_id":tenant_b,
        "email":email_b,
        "password":"another-long-password",
        "role":"admin",
    })
    token_b=client.post("/api/v1/auth/login",json={
        "email":email_b,"password":"another-long-password"
    }).json()["access_token"]
    response=client.get(
        "/api/v1/tickets",
        headers={"Authorization":"Bearer "+token_b},
    )
    assert response.status_code==200
    assert all(item["ticket_id"]!=ticket_id for item in response.json()["items"])
