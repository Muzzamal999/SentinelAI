import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.db.models import DESTINATION_PORT_FEATURE, Alert, Flow
from src.api.db.session import get_db
from src.api.deps import get_model_bundle, score_flow
from src.api.schemas import FlowIngestResponse, FlowOut, FlowSummaryOut
from src.utils.logging_config import get_logger

router = APIRouter(tags=["flows"])
logger = get_logger(__name__)

BENIGN_LABEL = "BENIGN"


@router.post("/flows/ingest", response_model=FlowIngestResponse)
def ingest_flow(payload: dict[str, float], db: Session = Depends(get_db)) -> FlowIngestResponse:
    bundle = get_model_bundle()
    expected = set(bundle.feature_columns)
    received = set(payload.keys())

    missing = expected - received
    unexpected = received - expected
    if missing or unexpected:
        raise HTTPException(
            status_code=422,
            detail={
                "error": "feature mismatch",
                "missing": sorted(missing),
                "unexpected": sorted(unexpected),
            },
        )

    scored = score_flow(payload)

    flow = Flow(
        features_json=json.dumps(payload),
        destination_port=int(payload[DESTINATION_PORT_FEATURE]),
        predicted_label=scored.predicted_label,
        confidence=scored.confidence,
        is_anomaly=scored.is_anomaly,
    )
    db.add(flow)
    db.flush()  # assign flow.id without committing yet

    alert_id = None
    alert_created = scored.predicted_label != BENIGN_LABEL or scored.is_anomaly
    if alert_created:
        alert = Alert(
            flow_id=flow.id,
            predicted_label=scored.predicted_label,
            confidence=scored.confidence,
            is_anomaly=scored.is_anomaly,
        )
        db.add(alert)
        db.flush()
        alert_id = alert.id
        logger.info(
            "alert_created flow_id=%s label=%s confidence=%.4f anomaly=%s",
            flow.id, scored.predicted_label, scored.confidence, scored.is_anomaly,
        )

    db.commit()

    return FlowIngestResponse(
        flow_id=flow.id,
        predicted_label=scored.predicted_label,
        confidence=scored.confidence,
        is_anomaly=scored.is_anomaly,
        alert_created=alert_created,
        alert_id=alert_id,
    )


@router.get("/flows", response_model=list[FlowSummaryOut])
def list_flows(
    limit: int = Query(500, ge=1, le=5000),
    label: str | None = None,
    db: Session = Depends(get_db),
) -> list[FlowSummaryOut]:
    """Lightweight (no raw features) listing — backs traffic-composition
    charts that need every ingested flow, not just alerted ones."""
    stmt = select(Flow).order_by(Flow.created_at.desc())
    if label is not None:
        stmt = stmt.where(Flow.predicted_label == label)
    stmt = stmt.limit(limit)

    flows = db.execute(stmt).scalars().all()
    return [
        FlowSummaryOut(
            flow_id=f.id,
            destination_port=f.destination_port,
            predicted_label=f.predicted_label,
            confidence=f.confidence,
            is_anomaly=f.is_anomaly,
            created_at=f.created_at,
        )
        for f in flows
    ]


@router.get("/flows/{flow_id}", response_model=FlowOut)
def get_flow(flow_id: int, db: Session = Depends(get_db)) -> FlowOut:
    flow = db.get(Flow, flow_id)
    if flow is None:
        raise HTTPException(status_code=404, detail=f"flow {flow_id} not found")

    return FlowOut(
        flow_id=flow.id,
        features=json.loads(flow.features_json),
        predicted_label=flow.predicted_label,
        confidence=flow.confidence,
        is_anomaly=flow.is_anomaly,
        created_at=flow.created_at,
    )
