def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_frontend_cors_preflight_allows_local_reviewer_origin(client):
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"



def test_readiness_endpoint_checks_database(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_request_id_is_returned_and_preserved_for_valid_uuid(client):
    request_id = "b2d8e3d1-4d2b-4f9d-8a71-1f72b62b3b4a"
    response = client.get("/health", headers={"X-Request-ID": request_id})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == request_id


def test_invalid_request_id_is_replaced_with_generated_uuid(client):
    import uuid

    response = client.get("/health", headers={"X-Request-ID": "not-a-uuid"})
    assert response.status_code == 200
    generated = response.headers["x-request-id"]
    assert str(uuid.UUID(generated)) == generated
    assert generated != "not-a-uuid"



def test_readiness_endpoint_fails_closed_when_database_is_unavailable(client, monkeypatch):
    from app.main import engine

    from sqlalchemy.exc import OperationalError

    def unavailable_connection():
        raise OperationalError("SELECT 1", {}, Exception("database unavailable"))

    monkeypatch.setattr(engine, "connect", unavailable_connection)
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert "database unavailable" not in response.text


def test_metrics_endpoint_is_disabled_by_default(client, monkeypatch):
    monkeypatch.delenv("METRICS_ENABLED", raising=False)
    response = client.get("/metrics")
    assert response.status_code == 404


def test_metrics_endpoint_exposes_bounded_route_metrics_when_enabled(client, monkeypatch):
    monkeypatch.setenv("METRICS_ENABLED", "true")
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "ai_support_http_requests_total" in response.text
    assert 'route="/health"' in response.text
