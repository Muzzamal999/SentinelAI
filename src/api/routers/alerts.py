from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.db.models import Alert
from src.api.db.session import get_db
from src.api.schemas import AlertOut

router = APIRouter(tags=["alerts"])


def _to_out(alert: Alert) -> AlertOut:
    return AlertOut(
        alert_id=alert.id,
        flow_id=alert.flow_id,
        predicted_label=alert.predicted_label,
        confidence=alert.confidence,
        is_anomaly=alert.is_anomaly,
        created_at=alert.created_at,
    )


@router.get("/alerts", response_model=list[AlertOut])
def list_alerts(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    label: str | None = None,
    since: datetime | None = None,
    db: Session = Depends(get_db),
) -> list[AlertOut]:
    stmt = select(Alert).order_by(Alert.created_at.desc())
    if label is not None:
        stmt = stmt.where(Alert.predicted_label == label)
    if since is not None:
        stmt = stmt.where(Alert.created_at >= since)
    stmt = stmt.offset(offset).limit(limit)

    alerts = db.execute(stmt).scalars().all()
    return [_to_out(a) for a in alerts]


@router.get("/alerts/{alert_id}", response_model=AlertOut)
def get_alert(alert_id: int, db: Session = Depends(get_db)) -> AlertOut:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail=f"alert {alert_id} not found")
    return _to_out(alert)
