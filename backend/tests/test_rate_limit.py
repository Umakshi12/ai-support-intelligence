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

        async def incr(self, key):
            self.counts[key] = self.counts.get(key, 0) + 1
            return self.counts[key]

        async def expire(self, key, seconds):
            return True

        async def ttl(self, key):
            return 60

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

