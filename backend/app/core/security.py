import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db, set_tenant_context
from app.models.identity import RevokedAccessToken, UserAccount

bearer_scheme = HTTPBearer(auto_error=False)
PBKDF2_ITERATIONS = 310_000
TOKEN_TTL_SECONDS = 3600


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _secret() -> str:
    secret = os.getenv("AUTH_SECRET_KEY", "")
    if os.getenv("APP_ENV", "development") != "development" and len(secret) < 32:
        raise RuntimeError("AUTH_SECRET_KEY must contain at least 32 characters outside development.")
    return secret or "development-only-change-this-secret-before-deploying"


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return "pbkdf2_sha256$" + str(PBKDF2_ITERATIONS) + "$" + _b64encode(salt) + "$" + _b64encode(derived)


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt_text, digest_text = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), _b64decode(salt_text), int(iterations))
        return hmac.compare_digest(actual, _b64decode(digest_text))
    except (ValueError, TypeError):
        return False


def create_access_token(user: UserAccount) -> str:
    now = int(time.time())
    header = _b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = _b64encode(json.dumps({
        "sub": user.id,
        "tenant_id": user.tenant_id,
        "role": user.role,
        "auth_version": user.auth_version,
        "jti": secrets.token_urlsafe(32),
        "iat": now,
        "exp": now + TOKEN_TTL_SECONDS,
    }, separators=(",", ":")).encode())
    signing_input = (header + "." + payload).encode("ascii")
    signature = hmac.new(_secret().encode(), signing_input, hashlib.sha256).digest()
    return header + "." + payload + "." + _b64encode(signature)


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        header_text, payload_text, signature_text = token.split(".")
        header = json.loads(_b64decode(header_text))
        payload = json.loads(_b64decode(payload_text))
        if header != {"alg": "HS256", "typ": "JWT"}:
            raise ValueError("Unsupported token header.")
        signing_input = (header_text + "." + payload_text).encode("ascii")
        expected = hmac.new(_secret().encode(), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64decode(signature_text)):
            raise ValueError("Invalid signature.")
        if not isinstance(payload.get("exp"), int) or payload["exp"] <= int(time.time()):
            raise ValueError("Expired token.")
        if not all(isinstance(payload.get(key), str) and payload[key] for key in ("sub", "tenant_id", "role", "jti")):
            raise ValueError("Invalid claims.")
        # Older tokens without auth_version are treated as version zero.
        auth_version = payload.get("auth_version", 0)
        if not isinstance(auth_version, int) or isinstance(auth_version, bool) or auth_version < 0:
            raise ValueError("Invalid authentication version.")
        payload["auth_version"] = auth_version
        return payload
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired access token.") from exc


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> UserAccount:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Bearer access token required.")
    claims = decode_access_token(credentials.credentials)
    if claims.get("purpose") is not None:
        raise HTTPException(status_code=401, detail="A full access token is required.")
    user = db.get(UserAccount, claims["sub"])
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="User account is unavailable.")
    if user.tenant_id != claims["tenant_id"] or user.role != claims["role"]:
        raise HTTPException(status_code=401, detail="Access token no longer matches the account.")
    if user.auth_version != claims["auth_version"]:
        raise HTTPException(status_code=401, detail="This session has been revoked. Please sign in again.")
    # Set transaction-local context before tenant-owned ORM queries run. PostgreSQL
    # RLS policies fail closed when this setting is absent or empty.
    set_tenant_context(db, user.tenant_id)
    revoked = db.scalar(select(RevokedAccessToken).where(RevokedAccessToken.token_id == claims["jti"]))
    if revoked is not None:
        raise HTTPException(status_code=401, detail="Access token has been revoked.")
    return user


def revoke_access_token(claims: dict[str, Any], db: Session) -> None:
    """Persist revocation until token expiry; safe to call more than once."""
    token_id = claims["jti"]
    if db.get(RevokedAccessToken, token_id) is None:
        db.add(RevokedAccessToken(
            token_id=token_id,
            user_id=claims["sub"],
            expires_at=datetime.fromtimestamp(claims["exp"], tz=timezone.utc),
        ))
        db.commit()


def require_reviewer(user: UserAccount = Depends(get_current_user)) -> UserAccount:
    if user.role not in {"admin", "reviewer"}:
        raise HTTPException(status_code=403, detail="Reviewer permission required.")
    return user


def require_admin(user: UserAccount = Depends(get_current_user)) -> UserAccount:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Tenant administrator permission required.")
    return user


def create_mfa_challenge_token(user: UserAccount) -> str:
    """Issue a five-minute signed token usable only at MFA verification."""
    now = int(time.time())
    header = _b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = _b64encode(json.dumps({
        "sub": user.id, "tenant_id": user.tenant_id, "role": user.role, "purpose": "mfa_challenge",
        "auth_version": user.auth_version, "jti": secrets.token_urlsafe(24),
        "iat": now, "exp": now + 300,
    }, separators=(",", ":")).encode())
    signing_input = (header + "." + payload).encode("ascii")
    signature = hmac.new(_secret().encode(), signing_input, hashlib.sha256).digest()
    return header + "." + payload + "." + _b64encode(signature)


def decode_mfa_challenge_token(token: str) -> dict[str, Any]:
    claims = decode_access_token(token)
    if claims.get("purpose") != "mfa_challenge":
        raise HTTPException(status_code=401, detail="Invalid MFA challenge.")
    return claims
