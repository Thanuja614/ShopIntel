"""Automation, threshold alert evaluation, and snapshot scheduling endpoints."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from automation.alert_rules import DEFAULT_ALERT_RULES, evaluate_alert_rules
from automation.scheduler import list_automation_snapshots, run_automation_cycle
from backend.api.deps import get_current_user, require_roles
from backend.db.models.auth import User
from backend.db.session import get_db

router = APIRouter(prefix="/automation", tags=["Automation & Alert Rules"])


class AutomationRunRequest(BaseModel):
    """Optional custom alert threshold overrides for an automation run."""

    thresholds: dict[str, float] = Field(default_factory=dict)


@router.get("/rules")
def get_alert_rules(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """List default alert rules and their live evaluated values without emitting duplicate alerts."""
    evaluation = evaluate_alert_rules(db, current_user.business_id or 1, persist_notifications=False)
    return {"definitions": DEFAULT_ALERT_RULES, "live_status": evaluation}


@router.post("/run", status_code=201)
def trigger_automation_cycle(
    payload: AutomationRunRequest,
    current_user: User = Depends(require_roles("admin", "business_owner", "analyst")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Execute an on-demand analytics snapshot and alert rules evaluation."""
    return run_automation_cycle(
        db,
        current_user.business_id or 1,
        user_id=current_user.id,
        thresholds=payload.thresholds,
    )


@router.get("/snapshots")
def get_automation_snapshots(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """List persisted automated analytics snapshots."""
    return list_automation_snapshots(db, current_user.business_id or 1)
