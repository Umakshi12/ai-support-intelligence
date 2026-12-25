"""Rate limiting for sensitive routes.

Development/test uses a process-local sliding window. Production requires a
shared Redis fixed-window counter so limits apply across workers/replicas.
Redis failures fail closed for sensitive endpoints.
"""
import hashlib
import ipaddress
import os
from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

_EVENTS = defaultdict(deque)
_LOCK = Lock()
_LAST_CLEANUP = monotonic()
_REDIS_CLIENT = None
_REDIS_URL = None
_REDIS_WINDOW_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
  redis.call('EXPIRE', KEYS[1], ARGV[1])
end
local ttl = redis.call('TTL', KEYS[1])
return {count, ttl}
"""


def reset_rate_limit_state() -> None:
    """Clear in-memory buckets; intended for isolated automated tests."""
    global _LAST_CLEANUP
    with _LOCK:
        _EVENTS.clear()
        _LAST_CLEANUP = monotonic()


async def _get_redis_client(url: str):
    global _REDIS_CLIENT, _REDIS_URL
    if _REDIS_CLIENT is None or _REDIS_URL != url:
        from redis.asyncio import Redis
        _REDIS_CLIENT = Redis.from_url(
            url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        _REDIS_URL = url
    return _REDIS_CLIENT


def resolve_client_ip(peer: str, forwarded_for: str | None, trusted_proxy_cidrs: str) -> str:
    """Resolve originating IP only through explicitly trusted proxy hops."""
    try:
        peer_ip = ipaddress.ip_address(peer)
        networks = [
            ipaddress.ip_network(item.strip(), strict=False)
            for item in trusted_proxy_cidrs.split(",")
            if item.strip()
        ]
    except ValueError:
        return peer

    if not any(peer_ip in network for network in networks):
        return str(peer_ip)
    if not forwarded_for:
        return str(peer_ip)

    try:
        chain = [ipaddress.ip_address(item.strip()) for item in forwarded_for.split(",")]
    except ValueError:
        return str(peer_ip)

    current = peer_ip
    for hop in reversed(chain):
        if not any(current in network for network in networks):
            break
        current = hop
    return str(current)


class SensitiveRouteRateLimitMiddleware(BaseHTTPMiddleware):
    LIMITS = {
        "/api/v1/auth/login": (10, 60),
        "/api/v1/auth/password/forgot": (5, 900),
        "/api/v1/auth/password/reset": (10, 900),
        "/api/v1/auth/mfa/verify": (8, 60),
        "/api/v1/auth/mfa/enroll/confirm": (8, 60),
        "/api/v1/auth/bootstrap": (5, 60),
        "/api/v1/users/invitations/accept": (10, 60),
        "/api/v1/users/invitations": (10, 60),
    }

    async def dispatch(self, request, call_next):
        global _LAST_CLEANUP
        policy = self.LIMITS.get(request.url.path)
        if policy is None or request.method != "POST":
            return await call_next(request)

        limit, window_seconds = policy
        direct_peer = request.client.host if request.client else "unknown"
        peer = resolve_client_ip(
            direct_peer,
            request.headers.get("x-forwarded-for"),
            os.getenv("TRUSTED_PROXY_CIDRS", ""),
        )
        redis_url = os.getenv("REDIS_URL", "").strip()
        environment = os.getenv("APP_ENV", "development").strip().lower()

        if redis_url:
            digest = hashlib.sha256(f"{peer}|{request.url.path}".encode()).hexdigest()
            key = f"ai-support:rate-limit:{digest}"
            try:
                client = await _get_redis_client(redis_url)
                count, ttl = await client.eval(_REDIS_WINDOW_SCRIPT, 1, key, window_seconds)
                if count > limit:
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "Too many requests. Please try again later."},
                        headers={"Retry-After": str(max(1, ttl))},
                    )
            except Exception:
                return JSONResponse(
                    status_code=503,
                    content={"detail": "Authentication throttling is temporarily unavailable."},
                    headers={"Retry-After": "5"},
                )
            return await call_next(request)

        if environment in {"production", "prod"}:
            return JSONResponse(
                status_code=503,
                content={"detail": "A shared REDIS_URL is required for production authentication throttling."},
                headers={"Retry-After": "5"},
            )

        # Local-only sliding window. Never use this branch for a multi-worker
        # production deployment.
        key = (peer, request.url.path)
        now = monotonic()
        with _LOCK:
            events = _EVENTS[key]
            cutoff = now - window_seconds
            while events and events[0] <= cutoff:
                events.popleft()

            if len(events) >= limit:
                retry_after = max(1, int(window_seconds - (now - events[0])))
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please try again later."},
                    headers={"Retry-After": str(retry_after)},
                )

            events.append(now)
            if now - _LAST_CLEANUP > 300:
                stale_cutoff = now - max(window for _, window in self.LIMITS.values())
                stale_keys = [
                    item_key for item_key, item_events in _EVENTS.items()
                    if not item_events or item_events[-1] <= stale_cutoff
                ]
                for item_key in stale_keys:
                    _EVENTS.pop(item_key, None)
                _LAST_CLEANUP = now

        return await call_next(request)


async def close_rate_limit_redis() -> None:
    """Close the optional shared Redis pool during application shutdown."""
    global _REDIS_CLIENT, _REDIS_URL
    if _REDIS_CLIENT is not None:
        await _REDIS_CLIENT.aclose()
    _REDIS_CLIENT = None
    _REDIS_URL = None
