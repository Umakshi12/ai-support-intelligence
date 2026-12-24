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

def test_production_requires_shared_redis_for_sensitive_routes(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("REDIS_URL", raising=False)
    client = TestClient(app, base_url="http://192.0.2.79")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "incorrect-password"},
    )
    assert response.status_code == 503
    assert "REDIS_URL" in response.json()["detail"]


def test_redis_rate_limit_is_shared_backend_and_returns_retry_after(monkeypatch):
    from app.core import rate_limit

    class FakeRedis:
        def __init__(self):
            self.counts = {}

        async def eval(self, _script, _key_count, key, _window):
            self.counts[key] = self.counts.get(key, 0) + 1
            return self.counts[key], 60

    fake = FakeRedis()

    async def get_fake_redis(_url):
        return fake

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("REDIS_URL", "redis://unused-test-host/0")
    monkeypatch.setattr(rate_limit, "_get_redis_client", get_fake_redis)
    client = TestClient(app, base_url="http://192.0.2.80")
    responses = [
        client.post(
            "/api/v1/auth/login",
            json={"email": "missing@example.com", "password": "incorrect-password"},
        )
        for _ in range(11)
    ]
    assert all(response.status_code == 401 for response in responses[:10])
    assert responses[10].status_code == 429
    assert responses[10].headers["Retry-After"] == "60"


def test_redis_failure_fails_closed(monkeypatch):
    from app.core import rate_limit

    async def unavailable(_url):
        raise OSError("redis unavailable")

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("REDIS_URL", "redis://unused-test-host/0")
    monkeypatch.setattr(rate_limit, "_get_redis_client", unavailable)
    client = TestClient(app, base_url="http://192.0.2.81")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "incorrect-password"},
    )
    assert response.status_code == 503


def test_forwarded_for_is_ignored_when_direct_peer_is_untrusted():
    from app.core.rate_limit import resolve_client_ip

    assert resolve_client_ip(
        "198.51.100.8",
        "203.0.113.9",
        "192.0.2.0/24",
    ) == "198.51.100.8"


def test_forwarded_for_is_used_when_direct_peer_is_trusted():
    from app.core.rate_limit import resolve_client_ip

    assert resolve_client_ip(
        "192.0.2.20",
        "198.51.100.9",
        "192.0.2.0/24",
    ) == "198.51.100.9"


def test_forwarded_for_walks_multiple_trusted_proxy_hops():
    from app.core.rate_limit import resolve_client_ip

    assert resolve_client_ip(
        "192.0.2.20",
        "198.51.100.9, 192.0.2.10",
        "192.0.2.0/24",
    ) == "198.51.100.9"


def test_malformed_forwarded_for_falls_back_to_direct_peer():
    from app.core.rate_limit import resolve_client_ip

    assert resolve_client_ip(
        "192.0.2.20",
        "not-an-ip",
        "192.0.2.0/24",
    ) == "192.0.2.20"


def test_invalid_trusted_proxy_configuration_fails_safe():
    from app.core.rate_limit import resolve_client_ip

    assert resolve_client_ip(
        "192.0.2.20",
        "198.51.100.9",
        "not-a-cidr",
    ) == "192.0.2.20"

