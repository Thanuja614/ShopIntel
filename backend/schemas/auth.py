"""Authentication, user profile, RBAC, and business account schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RoleResponse(BaseModel):
    """Role details with permission codes."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    permissions: list[str] = []


class BusinessCreateRequest(BaseModel):
    """Create a merchant business account."""

    name: str = Field(..., min_length=2, max_length=160)
    industry: str = Field(default="General Retail", max_length=100)
    currency: str = Field(default="USD", max_length=10)
    timezone: str = Field(default="UTC", max_length=64)


class BusinessResponse(BaseModel):
    """Business account summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    industry: str
    currency: str
    timezone: str
    is_active: bool
    created_at: datetime


class RegisterRequest(BaseModel):
    """New user registration payload."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    role: str = Field(default="analyst", pattern="^(admin|business_owner|analyst|staff)$")
    business_name: str | None = Field(default=None, max_length=160)
    business_id: int | None = None
    job_title: str | None = Field(default=None, max_length=120)


class LoginRequest(BaseModel):
    """Email/password authentication payload."""

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    """Refresh token rotation payload."""

    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    """Initiate password reset workflow."""

    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Complete password reset using single-use token."""

    token: str = Field(..., min_length=16)
    new_password: str = Field(..., min_length=8, max_length=128)


class UserResponse(BaseModel):
    """Authenticated user profile representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: str
    business_id: int | None = None
    business_name: str | None = None
    job_title: str | None = None
    phone: str | None = None
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT access and refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class ProfileUpdateRequest(BaseModel):
    """Self-service profile update payload."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    job_title: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=40)


class ChangePasswordRequest(BaseModel):
    """Self-service password change payload."""

    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


class UserAdminUpdateRequest(BaseModel):
    """Admin user management update payload."""

    role: str | None = Field(default=None, pattern="^(admin|business_owner|analyst|staff)$")
    is_active: bool | None = None
    business_id: int | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=150)


class SessionResponse(BaseModel):
    """User session info."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    jti: str
    ip_address: str | None = None
    user_agent: str | None = None
    expires_at: datetime
    is_revoked: bool
    created_at: datetime


class LoginActivityResponse(BaseModel):
    """Login attempt history record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email_attempted: str
    success: bool
    failure_reason: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    created_at: datetime

