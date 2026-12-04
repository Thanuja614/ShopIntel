"""Authentication, RBAC initialization, session tracking, and password reset service."""

from datetime import datetime, timedelta, timezone
import re
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from backend.core.config import get_settings
from backend.core.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    ValidationFailureError,
)
from backend.core.security import (
    JWTError,
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_secure_token,
    hash_password,
    hash_token,
    verify_password,
)
from backend.db.models.auth import (
    Business,
    LoginActivity,
    PasswordResetToken,
    Permission,
    Role,
    RolePermission,
    User,
    UserSession,
)
from backend.schemas.auth import (
    BusinessCreateRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserAdminUpdateRequest,
    UserResponse,
)
from backend.services.audit_service import record_audit_log

ROLE_PERMISSIONS: dict[str, tuple[str, list[str]]] = {
    "admin": (
        "Platform super-administrator with full system, user, and tenant access.",
        [
            "analytics:read",
            "analytics:run",
            "catalog:write",
            "orders:write",
            "datasets:manage",
            "reports:export",
            "admin:users",
            "admin:system",
        ],
    ),
    "business_owner": (
        "Business owner managing store operations, ML intelligence, and staff.",
        [
            "analytics:read",
            "analytics:run",
            "catalog:write",
            "orders:write",
            "datasets:manage",
            "reports:export",
            "admin:users",
        ],
    ),
    "analyst": (
        "Data analyst with access to dashboards, ML forecasts, datasets, and reports.",
        [
            "analytics:read",
            "analytics:run",
            "datasets:manage",
            "reports:export",
        ],
    ),
    "staff": (
        "Operations staff managing inventory, orders, and viewing core metrics.",
        [
            "analytics:read",
            "catalog:write",
            "orders:write",
        ],
    ),
}


def slugify(value: str) -> str:
    """Create a URL-safe slug from text."""
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "business"


def ensure_default_roles(db: Session) -> dict[str, Role]:
    """Seed canonical RBAC roles and permissions idempotently."""
    existing_perms = {p.code: p for p in db.query(Permission).all()}
    for _, (_, perm_codes) in ROLE_PERMISSIONS.items():
        for code in perm_codes:
            if code not in existing_perms:
                perm = Permission(code=code, description=code.replace(":", " ").title())
                db.add(perm)
                db.flush()
                existing_perms[code] = perm

    roles_map: dict[str, Role] = {r.name: r for r in db.query(Role).all()}
    for role_name, (description, perm_codes) in ROLE_PERMISSIONS.items():
        role = roles_map.get(role_name)
        if role is None:
            role = Role(name=role_name, description=description)
            db.add(role)
            db.flush()
            roles_map[role_name] = role

        current_perm_ids = {rp.permission_id for rp in role.permissions}
        for code in perm_codes:
            perm = existing_perms[code]
            if perm.id not in current_perm_ids:
                db.add(RolePermission(role_id=role.id, permission_id=perm.id))
    db.commit()
    return roles_map


def to_user_response(user: User) -> UserResponse:
    """Convert ORM User to UserResponse schema."""
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name if user.role else "analyst",
        business_id=user.business_id,
        business_name=user.business.name if user.business else None,
        job_title=user.job_title,
        phone=user.phone,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


def _issue_session_tokens(
    db: Session,
    user: User,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> TokenResponse:
    """Create JWT access + refresh tokens and persist a tracked UserSession."""
    settings = get_settings()
    jti = generate_secure_token(18)
    role_name = user.role.name if user.role else "analyst"
    access_token = create_access_token(
        subject=str(user.id),
        role=role_name,
        business_id=user.business_id,
        jti=jti,
    )
    refresh_token = create_refresh_token(
        subject=str(user.id),
        role=role_name,
        business_id=user.business_id,
        jti=jti,
    )
    session = UserSession(
        user_id=user.id,
        jti=jti,
        refresh_token_hash=hash_token(refresh_token),
        ip_address=ip_address,
        user_agent=(user_agent or "")[:255],
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(session)
    db.commit()
    db.refresh(user)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=to_user_response(user),
    )


def register_user(
    db: Session,
    payload: RegisterRequest,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> TokenResponse:
    """Register a new user account and optionally provision a new Business."""
    roles = ensure_default_roles(db)
    normalized_email = payload.email.lower().strip()
    if db.query(User).filter(User.email == normalized_email).first():
        raise ConflictError("An account with this email already exists.")

    business_id = payload.business_id
    if business_id is not None:
        business = db.query(Business).filter(Business.id == business_id).first()
        if not business:
            raise NotFoundError("Specified business account does not exist.")
    else:
        biz_name = (payload.business_name or f"{payload.full_name.split()[0]} Commerce").strip()
        base_slug = slugify(biz_name)
        slug = base_slug
        counter = 1
        while db.query(Business).filter(Business.slug == slug).first():
            counter += 1
            slug = f"{base_slug}-{counter}"
        business = Business(name=biz_name, slug=slug)
        db.add(business)
        db.flush()
        business_id = business.id

    role = roles.get(payload.role) or roles["analyst"]
    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        business_id=business_id,
        job_title=payload.job_title,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    db.add(
        LoginActivity(
            user_id=user.id,
            email_attempted=normalized_email,
            success=True,
            ip_address=ip_address,
            user_agent=(user_agent or "")[:255],
        )
    )
    record_audit_log(
        db,
        action="user.register",
        resource_type="user",
        resource_id=str(user.id),
        user_id=user.id,
        business_id=business_id,
        details={"role": role.name, "email": normalized_email},
        ip_address=ip_address,
    )
    return _issue_session_tokens(db, user, ip_address=ip_address, user_agent=user_agent)


def authenticate_user(
    db: Session,
    payload: LoginRequest,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> TokenResponse:
    """Authenticate credentials, log attempt, and issue JWT session tokens."""
    normalized_email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == normalized_email).first()

    if not user or not verify_password(payload.password, user.hashed_password):
        db.add(
            LoginActivity(
                user_id=user.id if user else None,
                email_attempted=normalized_email,
                success=False,
                failure_reason="Invalid email or password",
                ip_address=ip_address,
                user_agent=(user_agent or "")[:255],
            )
        )
        db.commit()
        raise AuthenticationError("Invalid email or password.")

    if not user.is_active:
        db.add(
            LoginActivity(
                user_id=user.id,
                email_attempted=normalized_email,
                success=False,
                failure_reason="Account disabled",
                ip_address=ip_address,
                user_agent=(user_agent or "")[:255],
            )
        )
        db.commit()
        raise AuthenticationError("This user account has been deactivated.")

    user.last_login_at = datetime.now(timezone.utc)
    db.add(
        LoginActivity(
            user_id=user.id,
            email_attempted=normalized_email,
            success=True,
            ip_address=ip_address,
            user_agent=(user_agent or "")[:255],
        )
    )
    record_audit_log(
        db,
        action="user.login",
        resource_type="user",
        resource_id=str(user.id),
        user_id=user.id,
        business_id=user.business_id,
        ip_address=ip_address,
    )
    return _issue_session_tokens(db, user, ip_address=ip_address, user_agent=user_agent)


def refresh_session_token(
    db: Session,
    refresh_token: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> TokenResponse:
    """Rotate refresh token and issue a fresh token pair."""
    try:
        payload = decode_token(refresh_token)
    except JWTError as exc:
        raise AuthenticationError("Invalid or expired refresh token.") from exc

    if payload.get("type") != "refresh":
        raise AuthenticationError("Provided token is not a refresh token.")

    jti = payload.get("jti")
    session = db.query(UserSession).filter(UserSession.jti == jti).first()
    if (
        not session
        or session.is_revoked
        or session.refresh_token_hash != hash_token(refresh_token)
    ):
        raise AuthenticationError("Session has been revoked or expired.")

    user = db.query(User).filter(User.id == session.user_id, User.is_active.is_(True)).first()
    if not user:
        raise AuthenticationError("User account is unavailable.")

    session.is_revoked = True
    return _issue_session_tokens(db, user, ip_address=ip_address, user_agent=user_agent)


def revoke_session(db: Session, user_id: int, jti: str) -> None:
    """Revoke a specific session by JTI."""
    session = (
        db.query(UserSession)
        .filter(UserSession.user_id == user_id, UserSession.jti == jti)
        .first()
    )
    if session:
        session.is_revoked = True
        db.commit()


def create_password_reset_token(db: Session, email: str) -> Tuple[Optional[str], str]:
    """Generate a single-use password reset token if email exists."""
    settings = get_settings()
    user = db.query(User).filter(User.email == email.lower().strip()).first()
    if not user:
        return None, "If an account exists for that email, a reset link has been generated."

    raw_token = generate_secure_token(32)
    reset_entry = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.reset_token_expire_minutes),
    )
    db.add(reset_entry)
    record_audit_log(
        db,
        action="user.password_reset_requested",
        resource_type="user",
        resource_id=str(user.id),
        user_id=user.id,
        business_id=user.business_id,
    )
    db.commit()
    return raw_token, "Password reset token generated."


def complete_password_reset(db: Session, payload: ResetPasswordRequest) -> None:
    """Validate reset token, update password, and revoke active sessions."""
    token_digest = hash_token(payload.token)
    entry = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == token_digest).first()
    now = datetime.now(timezone.utc)
    if not entry or entry.used_at is not None:
        raise ValidationFailureError("Invalid or already-used password reset token.")

    expires_at = entry.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        raise ValidationFailureError("Password reset token has expired.")

    user = db.query(User).filter(User.id == entry.user_id).first()
    if not user:
        raise NotFoundError("User account no longer exists.")

    user.hashed_password = hash_password(payload.new_password)
    entry.used_at = now
    db.query(UserSession).filter(UserSession.user_id == user.id).update({"is_revoked": True})
    record_audit_log(
        db,
        action="user.password_reset_completed",
        resource_type="user",
        resource_id=str(user.id),
        user_id=user.id,
        business_id=user.business_id,
    )
    db.commit()


def update_user_profile(db: Session, user: User, payload: ProfileUpdateRequest) -> User:
    """Update self-service user profile fields."""
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.job_title is not None:
        user.job_title = payload.job_title.strip()
    if payload.phone is not None:
        user.phone = payload.phone.strip()
    db.commit()
    db.refresh(user)
    return user


def admin_update_user(
    db: Session,
    target_user_id: int,
    payload: UserAdminUpdateRequest,
    actor: User,
) -> User:
    """Update user role, status, or business assignment by an administrator."""
    user = db.query(User).filter(User.id == target_user_id).first()
    if not user:
        raise NotFoundError("User not found.")

    if payload.role is not None:
        roles = ensure_default_roles(db)
        user.role_id = roles[payload.role].id
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.business_id is not None:
        biz = db.query(Business).filter(Business.id == payload.business_id).first()
        if not biz:
            raise NotFoundError("Business account not found.")
        user.business_id = biz.id
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()

    record_audit_log(
        db,
        action="admin.user_updated",
        resource_type="user",
        resource_id=str(user.id),
        user_id=actor.id,
        business_id=actor.business_id,
        details=payload.model_dump(exclude_none=True),
    )
    db.commit()
    db.refresh(user)
    return user


def create_business_account(db: Session, payload: BusinessCreateRequest, actor: User) -> Business:
    """Create a new business tenant."""
    base_slug = slugify(payload.name)
    slug = base_slug
    counter = 1
    while db.query(Business).filter(Business.slug == slug).first():
        counter += 1
        slug = f"{base_slug}-{counter}"

    biz = Business(
        name=payload.name.strip(),
        slug=slug,
        industry=payload.industry,
        currency=payload.currency.upper(),
        timezone=payload.timezone,
    )
    db.add(biz)
    db.flush()
    record_audit_log(
        db,
        action="admin.business_created",
        resource_type="business",
        resource_id=str(biz.id),
        user_id=actor.id,
        business_id=biz.id,
    )
    db.commit()
    db.refresh(biz)
    return biz


def list_user_sessions(db: Session, user_id: int) -> List[UserSession]:
    """Return recent sessions for a user."""
    return (
        db.query(UserSession)
        .filter(UserSession.user_id == user_id)
        .order_by(UserSession.created_at.desc())
        .limit(20)
        .all()
    )


def list_login_history(db: Session, user_id: Optional[int] = None, limit: int = 50) -> List[LoginActivity]:
    """Return login activity logs filtered optionally by user."""
    query = db.query(LoginActivity)
    if user_id is not None:
        query = query.filter(LoginActivity.user_id == user_id)
    return query.order_by(LoginActivity.created_at.desc()).limit(limit).all()

