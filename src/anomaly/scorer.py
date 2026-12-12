"""Loads the trained autoencoder once per process (mirrors
src/api/deps.py's pattern for the XGBoost model) and exposes the scoring
function the API wires into src/api/deps.py:score_flow. Returns None from
get_anomaly_bundle() if Phase 5 hasn't been run yet, so Phases 3/4 keep
working without it."""

import json
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import torch

from src.anomaly.autoencoder import Autoencoder
from src.utils.config import PROJECT_ROOT, load_config


@dataclass(frozen=True)
class AnomalyBundle:
    model: Autoencoder
    threshold: float


@lru_cache(maxsize=1)
def get_anomaly_bundle() -> AnomalyBundle | None:
    cfg = load_config()["anomaly"]
    artifacts_path = PROJECT_ROOT / cfg["artifacts_path"]
    metadata_path = artifacts_path / "anomaly_metadata.json"
    weights_path = artifacts_path / "autoencoder.pt"

    if not metadata_path.exists() or not weights_path.exists():
        return None

    metadata = json.loads(metadata_path.read_text())
    model = Autoencoder(input_dim=metadata["input_dim"], hidden_dims=metadata["hidden_dims"])
    model.load_state_dict(torch.load(weights_path, map_location="cpu"))
    model.eval()

    return AnomalyBundle(model=model, threshold=float(metadata["threshold"]))


def reconstruction_error(bundle: AnomalyBundle, scaled_row: np.ndarray) -> float:
    with torch.no_grad():
        reconstruction = bundle.model(torch.from_numpy(scaled_row.astype(np.float32))).numpy()
    return float(np.mean((scaled_row - reconstruction) ** 2))


def is_anomalous(bundle: AnomalyBundle, scaled_row: np.ndarray) -> tuple[bool, float]:
    """Flagged purely on reconstruction error vs. the BENIGN-derived
    threshold — deliberately independent of the XGBoost classifier's
    confidence. An earlier design gated this on low classifier confidence
    too, but tree ensembles like XGBoost extrapolate confidently even on
    wildly out-of-distribution input (verified empirically: random/
    adversarial feature rows got >99% confidence BENIGN predictions while
    their reconstruction error was 1000x the threshold). Gating on
    confidence would have silenced the detector on exactly the inputs it
    exists to catch. is_anomaly is reported alongside predicted_label, not
    instead of it — a confidently-classified attack (e.g. DDoS) can
    legitimately carry is_anomaly=True too (it genuinely looks unlike
    BENIGN traffic); that's a feature, not a false positive."""
    error = reconstruction_error(bundle, scaled_row)
    return error > bundle.threshold, error
