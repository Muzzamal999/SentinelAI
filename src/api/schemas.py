"""Pydantic response models. The flow-ingest *request* body is a flat
dict[str, float] keyed by model_metadata.json's feature_columns (names like
"Flow Bytes/s" aren't valid Python identifiers, so it's validated by hand in
the route rather than forced into a field-per-feature model — see
docs/system_specification.md section 4.1)."""

from datetime import datetime

from pydantic import BaseModel


class FlowIngestResponse(BaseModel):
    flow_id: int
    predicted_label: str
    confidence: float
    is_anomaly: bool
    alert_created: bool
    alert_id: int | None = None


class FlowOut(BaseModel):
    flow_id: int
    features: dict[str, float]
    predicted_label: str
    confidence: float
    is_anomaly: bool
    created_at: datetime


class FlowSummaryOut(BaseModel):
    flow_id: int
    destination_port: int
    predicted_label: str
    confidence: float
    is_anomaly: bool
    created_at: datetime


class AlertOut(BaseModel):
    alert_id: int
    flow_id: int
    predicted_label: str
    confidence: float
    is_anomaly: bool
    created_at: datetime


class FeatureContributionOut(BaseModel):
    feature: str
    shap_value: float
    value: float


class FlowExplainOut(BaseModel):
    flow_id: int
    predicted_label: str
    top_features: list[FeatureContributionOut]


class IncidentReportOut(BaseModel):
    alert_id: int
    severity: str
    summary: str
    recommended_action: str
    generated_at: datetime


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    capture_auto_started: bool = False
    capture_message: str | None = None


class CaptureStatusOut(BaseModel):
    running: bool
    interface: str | None
    started_at: datetime | None
    last_error: str | None
    capability_binary_present: bool


class CaptureStartRequest(BaseModel):
    interface: str | None = None


class CaptureActionOut(BaseModel):
    success: bool
    message: str


class CurrentUserOut(BaseModel):
    username: str


class HealthOut(BaseModel):
    status: str


class ModelInfoOut(BaseModel):
    model_name: str
    model_type: str
    selection_metric: str
    feature_columns: list[str]
    label_classes: list[str]
    final_metrics: dict


class StatsOut(BaseModel):
    total_flows: int
    benign_count: int
    attack_count: int
    anomaly_count: int
    benign_rate: float


class ConfusionCountsOut(BaseModel):
    """Binary BENIGN-vs-attack counts from the held-out test set
    (Phase 2's false_positive_negative_analysis.json) — real, generated
    once at evaluation time, not computed from live traffic."""

    tp: int
    fn: int
    fp: int
    tn: int


class ModelComparisonRowOut(BaseModel):
    model: str
    accuracy: float
    precision_weighted: float
    recall_weighted: float
    f1_weighted: float
    f1_macro: float


class ModelEvaluationOut(BaseModel):
    confusion: ConfusionCountsOut
    model_comparison: list[ModelComparisonRowOut]


class IncidentReportListItemOut(BaseModel):
    alert_id: int
    flow_id: int
    predicted_label: str
    confidence: float
    severity: str
    summary: str
    recommended_action: str
    generated_at: datetime
