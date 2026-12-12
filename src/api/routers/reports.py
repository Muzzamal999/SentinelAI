from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.agent.client import AgentConfigError
from src.agent.triage import AgentResponseError, get_or_create_report
from src.api.db.models import Alert, IncidentReport
from src.api.db.session import get_db
from src.api.schemas import IncidentReportListItemOut, IncidentReportOut

router = APIRouter(tags=["reports"])


@router.get("/reports", response_model=list[IncidentReportListItemOut])
def list_reports(db: Session = Depends(get_db)) -> list[IncidentReportListItemOut]:
    """Every incident report generated so far (lazily, on request — see
    src/agent/triage.py), newest first."""
    stmt = (
        select(IncidentReport, Alert)
        .join(Alert, IncidentReport.alert_id == Alert.id)
        .order_by(IncidentReport.generated_at.desc())
    )
    rows = db.execute(stmt).all()
    return [
        IncidentReportListItemOut(
            alert_id=alert.id,
            flow_id=alert.flow_id,
            predicted_label=alert.predicted_label,
            confidence=alert.confidence,
            severity=report.severity,
            summary=report.summary,
            recommended_action=report.recommended_action,
            generated_at=report.generated_at,
        )
        for report, alert in rows
    ]


@router.get("/alerts/{alert_id}/report", response_model=IncidentReportOut)
def get_report(alert_id: int, db: Session = Depends(get_db)) -> IncidentReportOut:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail=f"alert {alert_id} not found")

    try:
        report = get_or_create_report(db, alert)
    except AgentConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AgentResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return IncidentReportOut(
        alert_id=report.alert_id,
        severity=report.severity,
        summary=report.summary,
        recommended_action=report.recommended_action,
        generated_at=report.generated_at,
    )
