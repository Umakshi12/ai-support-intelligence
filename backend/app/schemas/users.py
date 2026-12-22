from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


UserRole = Literal["admin", "reviewer", "agent"]


class InvitationCreateRequest(BaseModel):
    email: EmailStr
    role: UserRole = "agent"


class InvitationResponse(BaseModel):
    id: str
    email: str
    role: UserRole
    expires_at: datetime
    invitation_token: str
    delivery_status: Literal["not_sent"] = "not_sent"


class InvitationAcceptRequest(BaseModel):
    invitation_token: str = Field(min_length=20, max_length=256)
    password: str = Field(min_length=12, max_length=128)


class MemberResponse(BaseModel):
    id: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime


class RoleUpdateRequest(BaseModel):
    role: UserRole


class MemberStatusUpdateRequest(BaseModel):
    is_active: bool
