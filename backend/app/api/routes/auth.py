import hmac, os, uuid
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import TOKEN_TTL_SECONDS, bearer_scheme, create_access_token, decode_access_token, get_current_user, hash_password, revoke_access_token, verify_password
from app.models.identity import UserAccount
from app.schemas.auth import BootstrapRequest, LoginRequest, PasswordChangeRequest, TokenResponse, UserResponse
router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])
def _user_response(user: UserAccount) -> UserResponse:
    return UserResponse(id=user.id, tenant_id=user.tenant_id, email=user.email, role=user.role, is_active=user.is_active)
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
@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(UserAccount).where(UserAccount.email == request.email.lower()))
    if user is None or not user.is_active or not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return TokenResponse(access_token=create_access_token(user), expires_in=TOKEN_TTL_SECONDS, user=_user_response(user))
@router.get("/me", response_model=UserResponse)
def current_account(user: UserAccount = Depends(get_current_user)):
    return _user_response(user)


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    user: UserAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke the presented bearer token; other sessions remain active."""
    claims = decode_access_token(credentials.credentials)
    if claims["sub"] != user.id:
        raise HTTPException(status_code=401, detail="Invalid access token.")
    revoke_access_token(claims, db)
    return {"status": "logged_out"}


@router.post("/logout-all")
def logout_all_sessions(
    user: UserAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Invalidate every previously issued access token for the current account."""
    user.auth_version += 1
    db.add(user)
    db.commit()
    return {"status": "all_sessions_revoked"}


@router.post("/change-password")
def change_password(
    payload: PasswordChangeRequest,
    user: UserAccount = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change the current user's password and revoke every existing session."""
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if verify_password(payload.new_password, user.password_hash):
        raise HTTPException(status_code=400, detail="New password must differ from the current password.")
    user.password_hash = hash_password(payload.new_password)
    user.auth_version += 1
    db.add(user)
    db.commit()
    return {"status": "password_changed", "sessions_revoked": True}
