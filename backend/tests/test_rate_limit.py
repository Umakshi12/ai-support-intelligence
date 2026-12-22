from fastapi.testclient import TestClient

from app.main import app


def test_login_endpoint_is_rate_limited_per_peer():
    # A dedicated test peer avoids sharing the bucket with other TestClient tests.
    client = TestClient(app, base_url="http://192.0.2.77")
    responses = [
        client.post(
            "/api/v1/auth/login",
            json={"email": "missing@example.com", "password": "incorrect-password"},
        )
        for _ in range(11)
    ]

    assert all(response.status_code == 401 for response in responses[:10])
    assert responses[10].status_code == 429
    assert int(responses[10].headers["Retry-After"]) >= 1


def test_non_sensitive_endpoint_is_not_throttled():
    client = TestClient(app, base_url="http://192.0.2.78")
    responses = [client.get("/health") for _ in range(12)]
    assert all(response.status_code == 200 for response in responses)
