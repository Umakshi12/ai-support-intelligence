import os

import pytest
from fastapi.testclient import TestClient
from redis.asyncio import Redis

from app.core import rate_limit
from app.main import app

REDIS_URL = os.getenv("REDIS_RATE_LIMIT_TEST_URL")
pytestmark = pytest.mark.skipif(not REDIS_URL, reason="ephemeral Redis test service is not configured")


def test_sensitive_route_uses_real_shared_redis_counter(monkeypatch):
    import asyncio

    async def clear_redis():
        client = Redis.from_url(REDIS_URL, decode_responses=True)
        await client.flushdb()
        await client.aclose()

    asyncio.run(clear_redis())
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("REDIS_URL", REDIS_URL)
    rate_limit._REDIS_CLIENT = None
    rate_limit._REDIS_URL = None

    client = TestClient(app, base_url="http://192.0.2.82")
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

    async def close_redis():
        if rate_limit._REDIS_CLIENT is not None:
            await rate_limit._REDIS_CLIENT.aclose()
        rate_limit._REDIS_CLIENT = None
        rate_limit._REDIS_URL = None

    asyncio.run(close_redis())
