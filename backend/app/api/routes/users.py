import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, hash_password, require_admin
from app.models.identity import UserAccount, UserInvitation
from app.schemas.users import (
    InvitationAcceptRequest,
    InvitationCreateRequest,
    InvitationResponse,
    MemberResponse,
    MemberStatusUpdateRequest,
    RoleUpdateRequest,
)

router = APIRouter(prefix="/api/v1/users", tags=["tenant users"])
INVITATION_TTL_HOURS = 48


def _member_response(user: UserAccount) -> MemberResponse:
    return MemberResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.get("", response_model=list[MemberResponse])
def list_members(
    db: Session = Depends(get_db),
    admin: UserAccount = Depends(require_admin),
):
    users = db.scalars(
        select(UserAccount)
        .where(UserAccount.tenant_id == admin.tenant_id)
        .order_by(UserAccount.created_at.asc())
    ).all()
    return [_member_response(user) for user in users]


@router.post("/invitations", response_model=InvitationResponse, status_code=status.HTTP_201_CREATED)
def create_invitation(
    payload: InvitationCreateRequest,
    db: Session = Depends(get_db),
    admin: UserAccount = Depends(require_admin),
):
    email = str(payload.email).lower()
    existing_user = db.scalar(select(UserAccount).where(UserAccount.email == email))
    if existing_user is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    now = datetime.now(timezone.utc)
    pending = db.scalars(
        select(UserInvitation).where(
            UserInvitation.tenant_id == admin.tenant_id,
            UserInvitation.email == email,
            UserInvitation.accepted_at.is_(None),
        )
    ).all()
    for invitation in pending:
        invitation.expires_at = now

    raw_token = secrets.token_urlsafe(32)
    invitation = UserInvitation(
        id=str(uuid.uuid4()),
        tenant_id=admin.tenant_id,
        email=email,
        role=payload.role,
        token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        invited_by_user_id=admin.id,
        expires_at=now + timedelta(hours=INVITATION_TTL_HOURS),
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return InvitationResponse(
        id=invitation.id,
        email=invitation.email,
        role=invitation.role,
        expires_at=invitation.expires_at,
        invitation_token=raw_token,
        delivery_status="not_sent",
    )


@router.post("/invitations/accept", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
def accept_invitation(
    payload: InvitationAcceptRequest,
    db: Session = Depends(get_db),
):
    token_hash = hashlib.sha256(payload.invitation_token.encode("utf-8")).hexdigest()
    invitation = db.scalar(
        select(UserInvitation).where(UserInvitation.token_hash == token_hash)
    )
    now = datetime.now(timezone.utc)
    if invitation is None or invitation.accepted_at is not None:
        raise HTTPException(status_code=400, detail="Invitation is invalid, expired, or already used.")

    expires_at = invitation.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise HTTPException(status_code=400, detail="Invitation is invalid, expired, or already used.")

    if db.scalar(select(UserAccount).where(UserAccount.email == invitation.email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = UserAccount(
        id=str(uuid.uuid4()),
        tenant_id=invitation.tenant_id,
        email=invitation.email,
        password_hash=hash_password(payload.password),
        role=invitation.role,
        is_active=True,
    )
    invitation.accepted_at = now
    db.add(user)
    db.commit()
    db.refresh(user)
    return _member_response(user)


@router.patch("/{user_id}/role", response_model=MemberResponse)
def update_member_role(
    user_id: str,
    payload: RoleUpdateRequest,
    db: Session = Depends(get_db),
    admin: UserAccount = Depends(require_admin),
):
    member = db.scalar(
        select(UserAccount).where(
            UserAccount.id == user_id,
            UserAccount.tenant_id == admin.tenant_id,
        )
    )
    if member is None:
        raise HTTPException(status_code=404, detail="User not found.")

    if member.role == "admin" and payload.role != "admin" and member.is_active:
        active_admin_count = db.scalar(
            select(UserAccount).where(
                UserAccount.tenant_id == admin.tenant_id,
                UserAccount.role == "admin",
                UserAccount.is_active.is_(True),
            ).count()
        ) if False else None
        admins = db.scalars(
            select(UserAccount).where(
                UserAccount.tenant_id == admin.tenant_id,
                UserAccount.role == "admin",
                UserAccount.is_active.is_(True),
            )
        ).all()
        if len(admins) <= 1:
            raise HTTPException(status_code=409, detail="A tenant must retain at least one active administrator.")

    member.role = payload.role
    db.commit()
    db.refresh(member)
    return _member_response(member)


@router.patch("/{user_id}/status", response_model=MemberResponse)
def update_member_status(
    user_id: str,
    payload: MemberStatusUpdateRequest,
    db: Session = Depends(get_db),
    admin: UserAccount = Depends(require_admin),
):
    member = db.scalar(
        select(UserAccount).where(
            UserAccount.id == user_id,
            UserAccount.tenant_id == admin.tenant_id,
        )
    )
    if member is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if member.id == admin.id and not payload.is_active:
        raise HTTPException(status_code=409, detail="Administrators cannot deactivate their own account.")

    if member.role == "admin" and member.is_active and not payload.is_active:
        admins = db.scalars(
            select(UserAccount).where(
                UserAccount.tenant_id == admin.tenant_id,
                UserAccount.role == "admin",
                UserAccount.is_active.is_(True),
            )
        ).all()
        if len(admins) <= 1:
            raise HTTPException(status_code=409, detail="A tenant must retain at least one active administrator.")

    member.is_active = payload.is_active
    db.commit()
    db.refresh(member)
    return _member_response(member)
