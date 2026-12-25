from typing import Literal
from pydantic import BaseModel, Field, EmailStr

class BootstrapRequest(BaseModel):
    bootstrap_token: str = Field(min_length=16, max_length=512)
    tenant_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    role: Literal["admin","reviewer","agent"] = "admin"

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class UserResponse(BaseModel):
    id: str
    tenant_id: str
    email: str
    role: str
    is_active: bool
    mfa_enabled: bool = False

class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    user: UserResponse

class MfaChallengeResponse(BaseModel):
    requires_mfa: Literal[True] = True
    challenge_token: str
    expires_in: int = 300

class MfaCodeRequest(BaseModel):
    challenge_token: str = Field(min_length=20, max_length=4096)
    code: str = Field(min_length=6, max_length=32)

class MfaConfirmRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6)

class MfaDisableRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=6, max_length=32)

class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordResetConfirmRequest(BaseModel):
    token: str = Field(min_length=20, max_length=256)
    new_password: str = Field(min_length=12, max_length=128)
