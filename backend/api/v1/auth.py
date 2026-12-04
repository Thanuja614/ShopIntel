"""Authentication, profile, session, and password-reset endpoints."""

from typing import List

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from backend.api.deps import get_current_token_payload, get_current_user
from backend.core.exceptions import AuthenticationError
from backend.core.security import hash_password, verify_password
from backend.db.models.auth import User
from backend.db.session import get_db
from backend.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginActivityResponse,
    LoginRequest,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    SessionResponse,
    TokenResponse,
    UserResponse,
)
from backend.schemas.common import MessageResponse
from backend.services.auth_service import (
    authenticate_user,
    complete_password_reset,
    create_password_reset_token,
    list_login_history,
    list_user_sessions,
    refresh_session_token,
    register_user,
    revoke_session,
    to_user_response,
    update_user_profile,
)

router = APIRouter(prefix="/auth", tags=["Authentication & Profile"])


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Register a new ShopIntel user account."""
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return register_user(db, payload, ip_address=ip, user_agent=ua)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate with email and password to receive JWT access and refresh tokens."""
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return authenticate_user(db, payload, ip_address=ip, user_agent=ua)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    """Rotate a valid refresh token for a new token pair."""
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return refresh_session_token(db, payload.refresh_token, ip_address=ip, user_agent=ua)


@router.post("/logout", response_model=MessageResponse)
def logout(
    token_payload: dict = Depends(get_current_token_payload),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke the current session token."""
    jti = token_payload.get("jti", "")
    revoke_session(db, current_user.id, jti)
    return MessageResponse(message="Logged out successfully.")


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)) -> MessageResponse:
    """Generate a single-use password reset token."""
    raw_token, message = create_password_reset_token(db, payload.email)
    # In local/non-SMTP environments, return token in detail for testing/self-hosted flows
    return MessageResponse(
        message=message,
        detail=f"reset_token={raw_token}" if raw_token else None,
    )


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> MessageResponse:
    """Reset password using a valid single-use reset token."""
    complete_password_reset(db, payload)
    return MessageResponse(message="Password has been reset successfully.")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return the authenticated user's profile."""
    return to_user_response(current_user)


@router.patch("/me", response_model=UserResponse)
def update_me(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Update profile details for the authenticated user."""
    updated = update_user_profile(db, current_user, payload)
    return to_user_response(updated)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Change password after verifying the current password."""
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise AuthenticationError("Current password is incorrect.")
    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    return MessageResponse(message="Password updated successfully.")


@router.get("/sessions", response_model=List[SessionResponse])
def get_my_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[SessionResponse]:
    """List recent login sessions for the current user."""
    return [SessionResponse.model_validate(s) for s in list_user_sessions(db, current_user.id)]


@router.get("/login-history", response_model=List[LoginActivityResponse])
def get_my_login_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[LoginActivityResponse]:
    """List recent login attempts for the current user."""
    return [LoginActivityResponse.model_validate(item) for item in list_login_history(db, user_id=current_user.id)]

