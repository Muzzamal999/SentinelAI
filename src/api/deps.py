"""Loads the Phase 2 model/encoder/scaler artifacts exactly once per process
and exposes a single scoring function the routers call. No retraining and no
duplicate loading — reuses artifacts/ as-is."""

import json
from dataclasses import dataclass
from functools import lru_cache

import joblib
import pandas as pd

from src.anomaly.scorer import get_anomaly_bundle, is_anomalous
from src.utils.config import PROJECT_ROOT


@dataclass(frozen=True)
class ScoredFlow:
    predicted_label: str
    confidence: float
    is_anomaly: bool


@dataclass(frozen=True)
class ModelBundle:
    model: object
    pipeline: object
    label_encoder: object
    feature_columns: list[str]
    label_classes: list[str]
    metadata: dict


@lru_cache(maxsize=1)
def get_model_bundle() -> ModelBundle:
    metadata_path = PROJECT_ROOT / "artifacts" / "models" / "model_metadata.json"
    metadata = json.loads(metadata_path.read_text())

    model = joblib.load(PROJECT_ROOT / "artifacts" / "models" / f"{metadata['model_name']}.joblib")
    pipeline = joblib.load(PROJECT_ROOT / "artifacts" / "scalers" / "preprocessing_pipeline.joblib")
    label_encoder = joblib.load(PROJECT_ROOT / "artifacts" / "encoders" / "label_encoder.joblib")

    return ModelBundle(
        model=model,
        pipeline=pipeline,
        label_encoder=label_encoder,
        feature_columns=metadata["feature_columns"],
        label_classes=metadata["label_classes"],
        metadata=metadata,
    )


def score_flow(features: dict[str, float]) -> ScoredFlow:
    """Raw feature dict -> scaled -> XGBoost prediction, plus the Phase 5
    autoencoder's anomaly check on the same scaled row (if it's been
    trained — see src/anomaly/scorer.py). is_anomaly is reported alongside
    predicted_label, not instead of it: the two detectors are independent
    signals (see src/anomaly/scorer.py:is_anomalous for why confidence
    isn't part of the anomaly gate)."""
    bundle = get_model_bundle()

    row = pd.DataFrame([features])[bundle.feature_columns]
    scaled = bundle.pipeline.transform(row)
    proba = bundle.model.predict_proba(scaled)[0]

    idx = int(proba.argmax())
    predicted_label = str(bundle.label_encoder.inverse_transform([idx])[0])
    confidence = float(proba[idx])

    is_anomaly = False
    anomaly_bundle = get_anomaly_bundle()
    if anomaly_bundle is not None:
        is_anomaly, _error = is_anomalous(anomaly_bundle, scaled[0])

    return ScoredFlow(predicted_label=predicted_label, confidence=confidence, is_anomaly=is_anomaly)
