import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.api.db.models import Flow
from src.api.db.session import get_db
from src.api.schemas import FeatureContributionOut, FlowExplainOut
from src.explainability.shap_explainer import explain_flow

router = APIRouter(tags=["explainability"])


@router.get("/flows/{flow_id}/explain", response_model=FlowExplainOut)
def explain(
    flow_id: int,
    top_n: int = Query(8, ge=1, le=47),
    db: Session = Depends(get_db),
) -> FlowExplainOut:
    flow = db.get(Flow, flow_id)
    if flow is None:
        raise HTTPException(status_code=404, detail=f"flow {flow_id} not found")

    features = json.loads(flow.features_json)
    predicted_label, contributions = explain_flow(features, top_n=top_n)

    return FlowExplainOut(
        flow_id=flow.id,
        predicted_label=predicted_label,
        top_features=[
            FeatureContributionOut(feature=c.feature, shap_value=c.shap_value, value=c.value)
            for c in contributions
        ],
    )
