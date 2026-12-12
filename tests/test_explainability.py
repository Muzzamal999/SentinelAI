"""Phase 4 tests: SHAP additivity (the core correctness property of SHAP —
base_value + sum(shap_values) must equal the model's raw margin output for
the predicted class) and the API's /flows/{id}/explain endpoint."""

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.api.db.models import Base
from src.api.db.session import get_db
from src.api.security import get_current_user
from src.api.deps import get_model_bundle
from src.api.main import app
from src.explainability.shap_explainer import compute_full_explanation, explain_flow

DDOS_FLOW = {
    "Destination Port": 80.0, "Flow Duration": 1293792.0, "Total Fwd Packets": 3.0,
    "Total Length of Fwd Packets": 26.0, "Fwd Packet Length Max": 20.0,
    "Fwd Packet Length Min": 0.0, "Fwd Packet Length Mean": 8.666667,
    "Bwd Packet Length Max": 5840.0, "Bwd Packet Length Min": 0.0,
    "Flow Bytes/s": 8991.399, "Flow Packets/s": 7.7292175,
    "Flow IAT Mean": 143754.67, "Flow IAT Std": 430865.8,
    "Flow IAT Max": 1292730.0, "Flow IAT Min": 2.0, "Fwd IAT Mean": 373.5,
    "Fwd IAT Std": 523.9661, "Fwd IAT Min": 3.0, "Bwd IAT Total": 1293746.0,
    "Bwd IAT Mean": 215624.33, "Bwd IAT Std": 527671.94,
    "Bwd IAT Max": 1292730.0, "Bwd IAT Min": 2.0, "Fwd PSH Flags": 0.0,
    "Fwd URG Flags": 0.0, "Fwd Header Length": 72.0, "Bwd Header Length": 152.0,
    "Bwd Packets/s": 5.4104524, "Min Packet Length": 0.0,
    "Max Packet Length": 5840.0, "Packet Length Mean": 1057.5454,
    "Packet Length Variance": 3435230.8, "FIN Flag Count": 0.0,
    "RST Flag Count": 0.0, "PSH Flag Count": 1.0, "ACK Flag Count": 0.0,
    "URG Flag Count": 0.0, "Down/Up Ratio": 2.0,
    "Init_Win_bytes_forward": 8192.0, "Init_Win_bytes_backward": 229.0,
    "act_data_pkt_fwd": 2.0, "min_seg_size_forward": 20.0, "Active Mean": 0.0,
    "Active Std": 0.0, "Active Max": 0.0, "Active Min": 0.0, "Idle Std": 0.0,
}


def test_full_explanation_is_additively_consistent_with_model_margin():
    bundle = get_model_bundle()
    full = compute_full_explanation(DDOS_FLOW)

    assert full.predicted_label == "DDoS"

    import pandas as pd
    row = pd.DataFrame([DDOS_FLOW])[bundle.feature_columns]
    scaled = bundle.pipeline.transform(row)
    margin = bundle.model.predict(scaled, output_margin=True)[0][full.class_index]

    reconstructed = full.base_value + full.shap_values.sum()
    assert np.isclose(reconstructed, margin, atol=1e-2)


def test_explain_flow_returns_top_n_sorted_by_magnitude():
    predicted_label, contributions = explain_flow(DDOS_FLOW, top_n=5)

    assert predicted_label == "DDoS"
    assert len(contributions) == 5

    magnitudes = [abs(c.shap_value) for c in contributions]
    assert magnitudes == sorted(magnitudes, reverse=True)


@pytest.fixture()
def client():
    test_engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)
    TestSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)

    def _override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_user] = lambda: "test-user"
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_explain_endpoint_returns_contributions_for_ingested_flow(client):
    ingest_resp = client.post("/flows/ingest", json=DDOS_FLOW)
    flow_id = ingest_resp.json()["flow_id"]

    resp = client.get(f"/flows/{flow_id}/explain?top_n=6")
    assert resp.status_code == 200
    body = resp.json()
    assert body["predicted_label"] == "DDoS"
    assert len(body["top_features"]) == 6
    assert all("feature" in f and "shap_value" in f and "value" in f for f in body["top_features"])


def test_explain_missing_flow_is_404(client):
    resp = client.get("/flows/999999/explain")
    assert resp.status_code == 404
