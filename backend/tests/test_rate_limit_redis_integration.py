import os
import asyncio

import pytest
from fastapi.testclient import TestClient
from redis.asyncio import Redis

from app.core import rate_limit
from app.main import app

REDIS_URL = os.getenv("REDIS_RATE_LIMIT_TEST_URL")
pytestmark = pytest.mark.skipif(not REDIS_URL, reason="ephemeral Redis test service is not configured")


def test_sensitive_route_uses_real_shared_redis_counter(monkeypatch):
    async def clear_redis():
        client = Redis.from_url(REDIS_URL, decode_responses=True)
        await client.flushdb()
        await client.aclose()

    asyncio.run(clear_redis())
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("REDIS_URL", REDIS_URL)
    rate_limit._REDIS_CLIENT = None
    rate_limit._REDIS_URL = None

    with TestClient(app, base_url="http://192.0.2.82") as client:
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



def test_sensitive_route_redis_limit_is_atomic_under_concurrency(monkeypatch):
    import httpx

    async def exercise_concurrent_requests():
        redis_client = Redis.from_url(REDIS_URL, decode_responses=True)
        await redis_client.flushdb()
        await redis_client.aclose()

        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("REDIS_URL", REDIS_URL)
        rate_limit._REDIS_CLIENT = None
        rate_limit._REDIS_URL = None

        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://192.0.2.83") as client:
            async def attempt(index):
                return await client.post(
                    "/api/v1/auth/login",
                    json={"email": f"parallel-{index}@example.com", "password": "incorrect-password"},
                )

            responses = await asyncio.gather(*(attempt(index) for index in range(20)))
        statuses = [response.status_code for response in responses]
        assert statuses.count(401) == 10
        assert statuses.count(429) == 10
        assert all(int(response.headers.get("Retry-After", "0")) >= 1 for response in responses if response.status_code == 429)

    asyncio.run(exercise_concurrent_requests())
