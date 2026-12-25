import hmac, os, uuid, hashlib, secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    TOKEN_TTL_SECONDS, bearer_scheme, create_access_token, create_mfa_challenge_token,
    decode_access_token, decode_mfa_challenge_token, get_current_user, hash_password,
    revoke_access_token, verify_password,
)
from app.models.identity import PasswordResetToken, RevokedAccessToken, UserAccount
from app.schemas.auth import (
    BootstrapRequest, LoginRequest, PasswordChangeRequest, TokenResponse, UserResponse,
    MfaChallengeResponse, MfaCodeRequest, MfaConfirmRequest, MfaDisableRequest, PasswordResetRequest, PasswordResetConfirmRequest,
)
from app.services.email_sender import send_password_reset_email
from app.services.mfa_crypto import (
    decrypt_totp_secret, encrypt_totp_secret, generate_recovery_codes,
    generate_totp_secret, hash_recovery_code, verify_recovery_code, verify_totp, _totp,
)

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


def _user_response(user: UserAccount) -> UserResponse:
    return UserResponse(id=user.id, tenant_id=user.tenant_id, email=user.email, role=user.role, is_active=user.is_active, mfa_enabled=user.mfa_enabled)


def _token_response(user: UserAccount) -> TokenResponse:
    return TokenResponse(access_token=create_access_token(user), expires_in=TOKEN_TTL_SECONDS, user=_user_response(user))


def _decrypt_mfa_secret(encrypted: str) -> str:
    try:
        return decrypt_totp_secret(encrypted)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="MFA encryption configuration is unavailable.") from exc


def _encrypt_mfa_secret(secret: str) -> str:
    try:
        return encrypt_totp_secret(secret)
    except Exception as exc:
        raise HTTPException(status_code=503, detail="MFA encryption configuration is unavailable.") from exc


def _check_totp_and_counter(secret: str, code: str, last_counter: int):
    now = int(datetime.now(timezone.utc).timestamp())
    current = now // 30
    if not verify_totp(secret, code, at_time=now):
        return None
    for counter in (current, current - 1, current + 1):
        if counter > last_counter and hmac.compare_digest(_totp(secret, counter), code):
            return counter
    return None


def _consume_second_factor(user: UserAccount, code: str):
    if user.mfa_secret_encrypted:
        secret = _decrypt_mfa_secret(user.mfa_secret_encrypted)
        counter = _check_totp_and_counter(secret, code, user.mfa_last_totp_counter)
        if counter is not None:
            user.mfa_last_totp_counter = counter
            return True
    # Recovery hashes are removed in the same database transaction as the
    # session issuance decision. Locking the account row serializes consumers.
    hashes = list(user.mfa_recovery_code_hashes or [])
    for index, encoded in enumerate(hashes):
        if verify_recovery_code(code, encoded):
            hashes.pop(index)
            user.mfa_recovery_code_hashes = hashes
            return True
    return False


@router.post("/bootstrap", response_model=UserResponse, status_code=201)
def bootstrap_first_user(request: BootstrapRequest, db: Session = Depends(get_db)):
    expected = os.getenv("AUTH_BOOTSTRAP_TOKEN", "")
    if len(expected) < 16 or not hmac.compare_digest(request.bootstrap_token, expected):
        raise HTTPException(status_code=403, detail="Valid AUTH_BOOTSTRAP_TOKEN required.")
    if db.scalar(select(UserAccount).where(UserAccount.email == request.email.lower())):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    if db.scalar(select(UserAccount).where(UserAccount.tenant_id == request.tenant_id)):
        raise HTTPException(status_code=409, detail="This tenant has already been bootstrapped. Use the future invitation workflow for additional users.")
    user = UserAccount(id=str(uuid.uuid4()), tenant_id=request.tenant_id, email=request.email.lower(), password_hash=hash_password(request.password), role=request.role, is_active=True)
    db.add(user); db.commit(); db.refresh(user)
    return _user_response(user)


@router.post("/login")
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(UserAccount).where(UserAccount.email == request.email.lower()))
    if user is None or not user.is_active or not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if user.mfa_enabled:
        return MfaChallengeResponse(challenge_token=create_mfa_challenge_token(user))
    return _token_response(user)


@router.post("/mfa/verify", response_model=TokenResponse)
def verify_mfa_challenge(request: MfaCodeRequest, db: Session = Depends(get_db)):
    claims = decode_mfa_challenge_token(request.challenge_token)
    user_query = select(UserAccount).where(UserAccount.id == claims["sub"])
    if db.bind and db.bind.dialect.name == "postgresql":
        user_query = user_query.with_for_update()
    user = db.scalar(user_query)
    if user is None or not user.is_active or not user.mfa_enabled:
        raise HTTPException(status_code=401, detail="MFA challenge is no longer valid.")
    if user.tenant_id != claims["tenant_id"] or user.role != claims["role"] or user.auth_version != claims["auth_version"]:
        raise HTTPException(status_code=401, detail="MFA challenge is no longer valid.")
    if db.get(RevokedAccessToken, claims["jti"]) is not None:
        raise HTTPException(status_code=401, detail="MFA challenge has already been used.")
    if not _consume_second_factor(user, request.code):
        raise HTTPException(status_code=401, detail="Invalid or already-used authentication code.")
    db.add(user)
    db.add(RevokedAccessToken(
        token_id=claims["jti"], user_id=user.id,
        expires_at=datetime.fromtimestamp(claims["exp"], tz=timezone.utc),
    ))
    db.commit(); db.refresh(user)
    return _token_response(user)


@router.post("/mfa/enroll")
def begin_mfa_enrollment(user: UserAccount = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.mfa_enabled:
        raise HTTPException(status_code=409, detail="MFA is already enabled.")
    secret = generate_totp_secret()
    user.mfa_pending_secret_encrypted = _encrypt_mfa_secret(secret)
    user.mfa_pending_expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    db.add(user); db.commit()
    label = quote(user.email, safe="")
    issuer = quote("AI Support Intelligence", safe="")
    uri = f"otpauth://totp/{issuer}:{label}?secret={secret}&issuer={issuer}&algorithm=SHA1&digits=6&period=30"
    return {"secret": secret, "otpauth_uri": uri, "expires_in": 600, "message": "Add this account to your authenticator app, then confirm with its current code. The secret is shown only in this response."}


@router.post("/mfa/enroll/confirm")
def confirm_mfa_enrollment(request: MfaConfirmRequest, user: UserAccount = Depends(get_current_user), db: Session = Depends(get_db)):
    expires = user.mfa_pending_expires_at
    if user.mfa_enabled or not user.mfa_pending_secret_encrypted or not expires:
        raise HTTPException(status_code=409, detail="No pending MFA enrollment exists.")
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= datetime.now(timezone.utc):
        user.mfa_pending_secret_encrypted = None; user.mfa_pending_expires_at = None
        db.add(user); db.commit()
        raise HTTPException(status_code=410, detail="MFA enrollment expired. Start again.")
    secret = _decrypt_mfa_secret(user.mfa_pending_secret_encrypted)
    counter = _check_totp_and_counter(secret, request.code, -1)
    if counter is None:
        raise HTTPException(status_code=400, detail="Authenticator code is invalid.")
    codes = generate_recovery_codes()
    user.mfa_secret_encrypted = user.mfa_pending_secret_encrypted
    user.mfa_pending_secret_encrypted = None
    user.mfa_pending_expires_at = None
    user.mfa_enabled = True
    user.mfa_last_totp_counter = counter
    user.mfa_recovery_code_hashes = [hash_recovery_code(code) for code in codes]
    user.auth_version += 1
    db.add(user); db.commit()
    return {"status": "mfa_enabled", "recovery_codes": codes, "warning": "Save these recovery codes now. They are shown once and cannot be retrieved."}


@router.post("/mfa/disable")
def disable_mfa(request: MfaDisableRequest, user: UserAccount = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.mfa_enabled or not verify_password(request.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="MFA disable verification failed.")
    if not _consume_second_factor(user, request.code):
        raise HTTPException(status_code=400, detail="MFA disable verification failed.")
    user.mfa_enabled = False
    user.mfa_secret_encrypted = None
    user.mfa_pending_secret_encrypted = None
    user.mfa_pending_expires_at = None
    user.mfa_recovery_code_hashes = []
    user.mfa_last_totp_counter = -1
    user.auth_version += 1
    db.add(user); db.commit()
    return {"status": "mfa_disabled", "sessions_revoked": True}


@router.get("/me", response_model=UserResponse)
def current_account(user: UserAccount = Depends(get_current_user)):
    return _user_response(user)


@router.post("/logout")
def logout(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme), user: UserAccount = Depends(get_current_user), db: Session = Depends(get_db)):
    claims = decode_access_token(credentials.credentials)
    if claims["sub"] != user.id:
        raise HTTPException(status_code=401, detail="Invalid access token.")
    revoke_access_token(claims, db)
    return {"status": "logged_out"}


@router.post("/logout-all")
def logout_all_sessions(user: UserAccount = Depends(get_current_user), db: Session = Depends(get_db)):
    user.auth_version += 1
    db.add(user); db.commit()
    return {"status": "all_sessions_revoked"}




@router.post("/password/forgot", status_code=202)
def request_password_reset(request: PasswordResetRequest, db: Session = Depends(get_db)):
    """Request a reset link without disclosing whether an account exists."""
    generic = {"message": "If an active account matches that address, password reset instructions will be sent."}
    user_query = select(UserAccount).where(UserAccount.email == request.email.lower(), UserAccount.is_active.is_(True))
    if db.bind and db.bind.dialect.name == "postgresql":
        user_query = user_query.with_for_update()
    user = db.scalar(user_query)
    if user is None:
        return generic
    now = datetime.now(timezone.utc)
    db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user.id, PasswordResetToken.consumed_at.is_(None))
        .values(consumed_at=now)
    )
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    db.add(PasswordResetToken(
        token_hash=token_hash, user_id=user.id,
        expires_at=now + timedelta(minutes=20),
    ))
    db.commit()
    try:
        send_password_reset_email(user.email, raw_token)
    except Exception:
        # Do not log the token, reset URL, or recipient. Response stays
        # non-enumerating; operational email failures are handled by monitoring.
        import logging
        logging.getLogger("app.auth").exception("password_reset_delivery_failed")
    if os.getenv("APP_ENV", "development").strip().lower() == "development" and os.getenv("PASSWORD_RESET_EXPOSE_TOKEN", "false").strip().lower() in {"1", "true", "yes", "on"}:
        return {**generic, "development_reset_token": raw_token}
    return generic


@router.post("/password/reset")
def reset_password(request: PasswordResetConfirmRequest, db: Session = Depends(get_db)):
    """Consume a short-lived, one-time reset token and revoke all sessions."""
    token_hash = hashlib.sha256(request.token.encode("utf-8")).hexdigest()
    # Read the owner first, then lock user -> reset token. Forgot requests use
    # the same lock order, avoiding a user/token deadlock under concurrency.
    reset = db.get(PasswordResetToken, token_hash)
    if reset is None:
        raise HTTPException(status_code=400, detail="Reset link is invalid or expired. Request a new one.")
    user_query = select(UserAccount).where(UserAccount.id == reset.user_id)
    if db.bind and db.bind.dialect.name == "postgresql":
        user_query = user_query.with_for_update()
    user = db.scalar(user_query)
    if user is None or not user.is_active:
        raise HTTPException(status_code=400, detail="Reset link is invalid or expired. Request a new one.")
    reset_query = select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    if db.bind and db.bind.dialect.name == "postgresql":
        reset_query = reset_query.with_for_update()
    reset = db.scalar(reset_query)
    if reset is None or reset.user_id != user.id or reset.consumed_at is not None:
        raise HTTPException(status_code=400, detail="Reset link is invalid or expired. Request a new one.")
    expires = reset.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if expires <= now:
        raise HTTPException(status_code=400, detail="Reset link is invalid or expired. Request a new one.")
    user.password_hash = hash_password(request.new_password)
    user.auth_version += 1
    reset.consumed_at = now
    db.add(user); db.add(reset)
    db.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user.id, PasswordResetToken.consumed_at.is_(None))
        .values(consumed_at=now)
    )
    db.commit()
    return {"status": "password_reset", "sessions_revoked": True, "mfa_remains_enabled": user.mfa_enabled}


@router.post("/change-password")
def change_password(payload: PasswordChangeRequest, user: UserAccount = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if verify_password(payload.new_password, user.password_hash):
        raise HTTPException(status_code=400, detail="New password must differ from the current password.")
    user.password_hash = hash_password(payload.new_password)
    user.auth_version += 1
    db.add(user); db.commit()
    return {"status": "password_changed", "sessions_revoked": True}
