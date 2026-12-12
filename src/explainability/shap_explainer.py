"""SHAP explainability wrapper around the loaded XGBoost model (Phase 4).
TreeExplainer is exact and fast for tree ensembles — no KernelExplainer
sampling needed. Reuses the model already loaded by src.api.deps (no
duplicate disk load); only the (cheap) explainer wrapper is cached
separately. See docs/system_specification.md section 6."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import pandas as pd
import shap

from src.api.deps import get_model_bundle


@dataclass(frozen=True)
class FeatureContribution:
    feature: str
    shap_value: float
    value: float


@dataclass(frozen=True)
class FullExplanation:
    predicted_label: str
    class_index: int
    base_value: float
    shap_values: np.ndarray  # one value per feature, for the predicted class
    feature_values: dict[str, float]


@lru_cache(maxsize=1)
def get_explainer() -> shap.TreeExplainer:
    bundle = get_model_bundle()
    return shap.TreeExplainer(bundle.model)


def compute_full_explanation(features: dict[str, float]) -> FullExplanation:
    """SHAP values for every feature, for whichever class the model
    predicted. Exposed separately from explain_flow so tests can verify
    the additivity property without the top-N truncation in the way."""
    bundle = get_model_bundle()
    explainer = get_explainer()

    row = pd.DataFrame([features])[bundle.feature_columns]
    scaled = bundle.pipeline.transform(row)

    proba = bundle.model.predict_proba(scaled)[0]
    class_idx = int(proba.argmax())
    predicted_label = str(bundle.label_encoder.inverse_transform([class_idx])[0])

    explanation = explainer(scaled)

    return FullExplanation(
        predicted_label=predicted_label,
        class_index=class_idx,
        base_value=float(explanation.base_values[0][class_idx]),
        shap_values=explanation.values[0][:, class_idx],
        feature_values=dict(zip(bundle.feature_columns, row.iloc[0].tolist())),
    )


def explain_flow(features: dict[str, float], top_n: int = 8) -> tuple[str, list[FeatureContribution]]:
    """Top-N |SHAP value| feature contributions for the predicted class."""
    bundle = get_model_bundle()
    full = compute_full_explanation(features)

    order = np.argsort(np.abs(full.shap_values))[::-1][:top_n]
    contributions = [
        FeatureContribution(
            feature=bundle.feature_columns[i],
            shap_value=float(full.shap_values[i]),
            value=full.feature_values[bundle.feature_columns[i]],
        )
        for i in order
    ]
    return full.predicted_label, contributions
