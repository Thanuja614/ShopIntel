"""Admin management, RBAC, audit logs, notifications, and system health endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from backend.api.deps import get_current_user, require_roles
from backend.core.cache import cache
from backend.core.config import get_settings
from backend.core.mongo import doc_store
from backend.db.models.auth import Business, LoginActivity, Role, User
from backend.db.models.catalog import Product
from backend.db.models.commerce import Customer, Order
from backend.db.models.intelligence import AuditLog, Notification, UploadedDataset
from backend.db.session import get_db
from backend.schemas.auth import (
    BusinessCreateRequest,
    BusinessResponse,
    LoginActivityResponse,
    RoleResponse,
    UserAdminUpdateRequest,
    UserResponse,
)
from backend.schemas.common import MessageResponse
from backend.services.auth_service import (
    admin_update_user,
    create_business_account,
    ensure_default_roles,
    list_login_history,
    to_user_response,
)

router = APIRouter(prefix="/admin", tags=["Administration & Monitoring"])


@router.get("/overview")
def admin_overview(
    current_user: User = Depends(require_roles("admin", "business_owner")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return centralized admin overview metrics and system health."""
    business_id = current_user.business_id or 1
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        db_ok = False

    return {
        "system_health": {
            "status": "healthy" if db_ok else "degraded",
            "database_connected": db_ok,
            "cache_backend": cache.backend_name,
            "cache_stats": cache.stats(),
            "document_store_backend": doc_store.backend_name,
            "environment": get_settings().app_env,
        },
        "counts": {
            "users": db.query(User).count(),
            "businesses": db.query(Business).count(),
            "customers": db.query(Customer).filter(Customer.business_id == business_id).count(),
            "products": db.query(Product).filter(Product.business_id == business_id).count(),
            "orders": db.query(Order).filter(Order.business_id == business_id).count(),
            "datasets": db.query(UploadedDataset).filter(UploadedDataset.business_id == business_id).count(),
            "unread_notifications": db.query(Notification)
            .filter(Notification.business_id == business_id, Notification.is_read.is_(False))
            .count(),
        },
    }


@router.get("/users", response_model=list[UserResponse])
def list_users(
    current_user: User = Depends(require_roles("admin", "business_owner")),
    db: Session = Depends(get_db),
) -> list[UserResponse]:
    """List users (admins see all; business owners see their business)."""
    query = db.query(User).options(joinedload(User.role), joinedload(User.business))
    if current_user.role.name != "admin":
        query = query.filter(User.business_id == current_user.business_id)
    users = query.order_by(User.created_at.desc()).all()
    return [to_user_response(u) for u in users]


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user_by_admin(
    user_id: int,
    payload: UserAdminUpdateRequest,
    current_user: User = Depends(require_roles("admin", "business_owner")),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Update user role, status, or business assignment."""
    updated = admin_update_user(db, user_id, payload, actor=current_user)
    return to_user_response(updated)


@router.get("/roles", response_model=list[RoleResponse])
def list_roles(
    _current_user: User = Depends(require_roles("admin", "business_owner")),
    db: Session = Depends(get_db),
) -> list[RoleResponse]:
    """List RBAC roles and their assigned permissions."""
    ensure_default_roles(db)
    roles = db.query(Role).options(joinedload(Role.permissions)).all()
    return [
        RoleResponse(
            id=r.id,
            name=r.name,
            description=r.description,
            permissions=[rp.permission.code for rp in r.permissions if rp.permission],
        )
        for r in roles
    ]


@router.get("/businesses", response_model=list[BusinessResponse])
def list_businesses(
    current_user: User = Depends(require_roles("admin", "business_owner")),
    db: Session = Depends(get_db),
) -> list[BusinessResponse]:
    """List business accounts."""
    query = db.query(Business)
    if current_user.role.name != "admin":
        query = query.filter(Business.id == current_user.business_id)
    return [BusinessResponse.model_validate(b) for b in query.order_by(Business.id.asc()).all()]


@router.post("/businesses", response_model=BusinessResponse, status_code=201)
def add_business(
    payload: BusinessCreateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> BusinessResponse:
    """Create a new business tenant (admin only)."""
    biz = create_business_account(db, payload, actor=current_user)
    return BusinessResponse.model_validate(biz)


@router.get("/audit-logs")
def get_audit_logs(
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    user_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(require_roles("admin", "business_owner")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """Return recent security and operations audit logs with optional filters."""
    query = db.query(AuditLog)
    if current_user.role.name != "admin":
        query = query.filter(AuditLog.business_id == current_user.business_id)
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action.strip()}%"))
    if resource_type:
        query = query.filter(AuditLog.resource_type == resource_type.strip())
    if user_id is not None:
        query = query.filter(AuditLog.user_id == user_id)
    logs = query.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": item.id,
            "business_id": item.business_id,
            "user_id": item.user_id,
            "action": item.action,
            "resource_type": item.resource_type,
            "resource_id": item.resource_id,
            "details_json": item.details_json,
            "ip_address": item.ip_address,
            "created_at": item.created_at,
        }
        for item in logs
    ]


@router.get("/audit-logs/summary")
def get_audit_logs_summary(
    current_user: User = Depends(require_roles("admin", "business_owner")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return aggregated audit log counts grouped by action and resource type."""
    base_filter = []
    if current_user.role.name != "admin":
        base_filter.append(AuditLog.business_id == current_user.business_id)

    total = db.query(AuditLog).filter(*base_filter).count()
    action_rows = (
        db.query(AuditLog.action, func.count(AuditLog.id))
        .filter(*base_filter)
        .group_by(AuditLog.action)
        .order_by(func.count(AuditLog.id).desc())
        .all()
    )
    resource_rows = (
        db.query(AuditLog.resource_type, func.count(AuditLog.id))
        .filter(*base_filter)
        .group_by(AuditLog.resource_type)
        .order_by(func.count(AuditLog.id).desc())
        .all()
    )
    return {
        "total_events": total,
        "by_action": [{"action": a, "count": int(c)} for a, c in action_rows],
        "by_resource_type": [{"resource_type": r, "count": int(c)} for r, c in resource_rows],
    }


@router.get("/login-activities", response_model=list[LoginActivityResponse])
def get_all_login_activities(
    limit: int = Query(default=100, ge=1, le=300),
    _current_user: User = Depends(require_roles("admin", "business_owner")),
    db: Session = Depends(get_db),
) -> list[LoginActivityResponse]:
    """Return global authentication activity history."""
    rows: list[LoginActivity] = list_login_history(db, user_id=None, limit=limit)
    return [LoginActivityResponse.model_validate(r) for r in rows]


@router.get("/notifications")
def list_notifications(
    unread_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """List platform alerts and notifications for the business."""
    query = db.query(Notification).filter(Notification.business_id == (current_user.business_id or 1))
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))
    rows = query.order_by(Notification.created_at.desc()).limit(50).all()
    return [
        {
            "id": n.id,
            "category": n.category,
            "severity": n.severity,
            "title": n.title,
            "message": n.message,
            "is_read": n.is_read,
            "created_at": n.created_at,
        }
        for n in rows
    ]


@router.post("/notifications/{notification_id}/read", response_model=MessageResponse)
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Mark a notification as read."""
    notif = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.business_id == (current_user.business_id or 1),
        )
        .first()
    )
    if notif:
        notif.is_read = True
        db.commit()
    return MessageResponse(message="Notification marked as read.")


@router.post("/cache/clear", response_model=MessageResponse)
def clear_business_cache(
    current_user: User = Depends(require_roles("admin", "business_owner")),
) -> MessageResponse:
    """Clear cached analytics computations for the business."""
    removed = cache.clear_prefix(f"analytics:{current_user.business_id or 1}:")
    return MessageResponse(message="Analytics cache cleared.", detail=f"removed={removed}")

