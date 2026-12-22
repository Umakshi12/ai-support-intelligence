"""Process-local request throttling for sensitive authentication endpoints.

This is a conservative single-process safety net. Production deployments with
multiple workers/replicas must also enforce shared limits at the gateway.
"""
from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

_EVENTS = defaultdict(deque)
_LOCK = Lock()
_LAST_CLEANUP = monotonic()


def reset_rate_limit_state() -> None:
    """Clear in-memory buckets; intended for isolated automated tests."""
    global _LAST_CLEANUP
    with _LOCK:
        _EVENTS.clear()
        _LAST_CLEANUP = monotonic()


class SensitiveRouteRateLimitMiddleware(BaseHTTPMiddleware):
    LIMITS = {
        "/api/v1/auth/login": (10, 60),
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
        # Use the direct peer address only. Do not trust X-Forwarded-For here;
        # configure trusted-proxy handling at the deployment gateway instead.
        peer = request.client.host if request.client else "unknown"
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
