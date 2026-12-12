"""Trigger logic for Phase 6: builds the LLM's prompt context from an
Alert (reusing Phase 4's SHAP explainer — no recomputation), calls the
agent (retrying once on a malformed response), and caches the result in
incident_reports so a repeat request never calls the LLM twice for the
same alert. See docs/system_specification.md section 8."""

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.agent.client import call_agent
from src.agent.prompts import AlertContext, build_system_prompt, build_user_prompt, parse_response
from src.api.db.models import Alert, Flow, IncidentReport
from src.explainability.shap_explainer import explain_flow
from src.utils.config import load_config
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

MAX_ATTEMPTS = 2


class AgentResponseError(RuntimeError):
    """Raised when the LLM's response can't be parsed into a valid report
    after retrying — distinct from a configuration error."""


def _count_similar_alerts(db: Session, alert: Alert, lookback_minutes: int) -> int:
    since = datetime.now(timezone.utc) - timedelta(minutes=lookback_minutes)
    stmt = (
        select(Alert)
        .where(Alert.predicted_label == alert.predicted_label)
        .where(Alert.created_at >= since)
        .where(Alert.id != alert.id)
    )
    return len(db.execute(stmt).scalars().all())


def _build_context(db: Session, alert: Alert) -> AlertContext:
    cfg = load_config()["agent"]
    flow = db.get(Flow, alert.flow_id)
    features = json.loads(flow.features_json)
    _, top_features = explain_flow(features, top_n=cfg["top_shap_features"])

    return AlertContext(
        alert_id=alert.id,
        predicted_label=alert.predicted_label,
        confidence=alert.confidence,
        is_anomaly=alert.is_anomaly,
        top_features=top_features,
        similar_alert_count=_count_similar_alerts(db, alert, cfg["lookback_minutes"]),
        lookback_minutes=cfg["lookback_minutes"],
    )


def get_or_create_report(db: Session, alert: Alert) -> IncidentReport:
    existing = db.execute(
        select(IncidentReport).where(IncidentReport.alert_id == alert.id)
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    context = _build_context(db, alert)
    system_prompt = build_system_prompt()
    user_prompt = build_user_prompt(context)

    parsed = None
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        raw = call_agent(system_prompt, user_prompt)
        try:
            parsed = parse_response(raw)
            break
        except ValueError as exc:
            last_error = exc
            logger.warning("malformed agent response on attempt %d/%d: %s", attempt, MAX_ATTEMPTS, exc)

    if parsed is None:
        raise AgentResponseError(f"agent returned an unparsable response {MAX_ATTEMPTS} times: {last_error}")

    report = IncidentReport(
        alert_id=alert.id,
        severity=parsed["severity"],
        summary=parsed["summary"],
        recommended_action=parsed["recommended_action"],
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    logger.info("incident_report_created alert_id=%s severity=%s", alert.id, parsed["severity"])
    return report
