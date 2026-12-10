"""Automated analytics snapshot runner and execution ledger."""

import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from analytics.business_analytics import get_business_dashboard
from automation.alert_rules import evaluate_alert_rules
from backend.db.models.intelligence import AnalyticsResult, DataProcessingLog


def run_automation_cycle(
    db: Session,
    business_id: int,
    user_id: int | None = None,
    thresholds: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Persist an executive KPI snapshot and evaluate alert threshold rules."""
    dash = get_business_dashboard(db, business_id)
    alerts = evaluate_alert_rules(db, business_id, thresholds=thresholds, persist_notifications=True)
    period_label = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")

    snapshot = AnalyticsResult(
        business_id=business_id,
        metric_group="scheduled_executive_snapshot",
        period_label=period_label,
        payload_json=json.dumps({"kpis": dash["kpis"], "alerts_triggered": alerts["triggered_count"]}),
    )
    db.add(snapshot)
    db.flush()

    db.add(
        DataProcessingLog(
            business_id=business_id,
            user_id=user_id,
            action="automation_cycle_executed",
            status="completed",
            records_processed=alerts["rules_evaluated"],
            details_json=json.dumps({"snapshot_id": snapshot.id, "triggered": alerts["triggered_count"]}),
        )
    )
    db.commit()
    db.refresh(snapshot)

    return {
        "snapshot_id": snapshot.id,
        "period_label": period_label,
        "kpis": dash["kpis"],
        "alerts": alerts,
    }


def list_automation_snapshots(db: Session, business_id: int, limit: int = 20) -> list[dict[str, Any]]:
    """Return recent persisted analytics snapshots."""
    rows = (
        db.query(AnalyticsResult)
        .filter(
            AnalyticsResult.business_id == business_id,
            AnalyticsResult.metric_group == "scheduled_executive_snapshot",
        )
        .order_by(AnalyticsResult.computed_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "period_label": r.period_label,
            "payload": json.loads(r.payload_json),
            "computed_at": r.computed_at,
        }
        for r in rows
    ]
