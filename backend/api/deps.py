"""FastAPI authentication and RBAC authorization dependencies."""

from collections.abc import Callable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from backend.core.exceptions import AuthenticationError, AuthorizationError
from backend.core.security import JWTError, decode_token
from backend.db.models.auth import User, UserSession
from backend.db.session import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_token_payload(token: str = Depends(oauth2_scheme)) -> dict:
    """Decode and verify the bearer JWT access token."""
    try:
        payload = decode_token(token)
    except JWTError as exc:
        raise AuthenticationError("Invalid or expired access token.") from exc

    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type.")
    return payload


def get_current_user(
    payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> User:
    """Load the authenticated active user and verify session is not revoked."""
    user_id = payload.get("sub")
    jti = payload.get("jti")
    if not user_id:
        raise AuthenticationError("Token missing subject claim.")

    session = db.query(UserSession).filter(UserSession.jti == jti).first()
    if session is not None and session.is_revoked:
        raise AuthenticationError("Session has been revoked. Please log in again.")

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user or not user.is_active:
        raise AuthenticationError("User account is inactive or missing.")
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Dependency factory enforcing RBAC role membership."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        role_name = current_user.role.name if current_user.role else ""
        if role_name not in allowed_roles:
            raise AuthorizationError(
                f"Role '{role_name}' is not authorized. Required: {', '.join(allowed_roles)}."
            )
        return current_user

    return _checker

