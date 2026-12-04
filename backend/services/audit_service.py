"""Audit logging and notification persistence helpers."""

import json
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from backend.db.models.intelligence import AuditLog, Notification


def record_audit_log(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    user_id: Optional[int] = None,
    business_id: Optional[int] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    """Write an immutable audit log entry."""
    entry = AuditLog(
        business_id=business_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        details_json=json.dumps(details, default=str) if details else None,
        ip_address=ip_address,
    )
    db.add(entry)
    db.flush()
    return entry


def create_notification(
    db: Session,
    business_id: int,
    category: str,
    title: str,
    message: str,
    severity: str = "info",
    user_id: Optional[int] = None,
) -> Notification:
    """Create a user or business-wide alert notification."""
    notif = Notification(
        business_id=business_id,
        user_id=user_id,
        category=category,
        severity=severity,
        title=title,
        message=message,
    )
    db.add(notif)
    db.flush()
    return notif

