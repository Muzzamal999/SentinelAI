"""API tests (Phase 3). Each test gets an isolated in-memory SQLite DB via a
dependency override, so nothing here touches artifacts/sentinelai.db. Sample
feature dicts are real raw CIC-IDS2017 rows (one BENIGN, one DDoS), hand
-verified to round-trip through the real model/pipeline/encoder — see
docs/system_specification.md section 4.1 for the ingest contract."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.api.db.models import Base
from src.api.db.session import get_db
from src.api.security import get_current_user
from src.api.main import app

BENIGN_FLOW = {
    "Destination Port": 54865.0, "Flow Duration": 3.0, "Total Fwd Packets": 2.0,
    "Total Length of Fwd Packets": 12.0, "Fwd Packet Length Max": 6.0,
    "Fwd Packet Length Min": 6.0, "Fwd Packet Length Mean": 6.0,
    "Bwd Packet Length Max": 0.0, "Bwd Packet Length Min": 0.0,
    "Flow Bytes/s": 4000000.0, "Flow Packets/s": 666666.7, "Flow IAT Mean": 3.0,
    "Flow IAT Std": 0.0, "Flow IAT Max": 3.0, "Flow IAT Min": 3.0,
    "Fwd IAT Mean": 3.0, "Fwd IAT Std": 0.0, "Fwd IAT Min": 3.0,
    "Bwd IAT Total": 0.0, "Bwd IAT Mean": 0.0, "Bwd IAT Std": 0.0,
    "Bwd IAT Max": 0.0, "Bwd IAT Min": 0.0, "Fwd PSH Flags": 0.0,
    "Fwd URG Flags": 0.0, "Fwd Header Length": 40.0, "Bwd Header Length": 0.0,
    "Bwd Packets/s": 0.0, "Min Packet Length": 6.0, "Max Packet Length": 6.0,
    "Packet Length Mean": 6.0, "Packet Length Variance": 0.0,
    "FIN Flag Count": 0.0, "RST Flag Count": 0.0, "PSH Flag Count": 0.0,
    "ACK Flag Count": 1.0, "URG Flag Count": 0.0, "Down/Up Ratio": 0.0,
    "Init_Win_bytes_forward": 33.0, "Init_Win_bytes_backward": -1.0,
    "act_data_pkt_fwd": 1.0, "min_seg_size_forward": 20.0, "Active Mean": 0.0,
    "Active Std": 0.0, "Active Max": 0.0, "Active Min": 0.0, "Idle Std": 0.0,
}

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


@pytest.fixture()
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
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


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_model_info(client):
    resp = client.get("/model/info")
    assert resp.status_code == 200
    body = resp.json()
    assert body["model_name"] == "xgboost"
    assert len(body["label_classes"]) == 15


def test_ingest_benign_flow_creates_no_alert(client):
    resp = client.post("/flows/ingest", json=BENIGN_FLOW)
    assert resp.status_code == 200
    body = resp.json()
    assert body["predicted_label"] == "BENIGN"
    assert body["alert_created"] is False
    assert body["alert_id"] is None
    assert body["confidence"] > 0.9


def test_ingest_attack_flow_creates_alert(client):
    resp = client.post("/flows/ingest", json=DDOS_FLOW)
    assert resp.status_code == 200
    body = resp.json()
    assert body["predicted_label"] == "DDoS"
    assert body["alert_created"] is True
    assert body["alert_id"] is not None


def test_ingest_missing_feature_is_rejected(client):
    incomplete = dict(BENIGN_FLOW)
    del incomplete["Destination Port"]
    resp = client.post("/flows/ingest", json=incomplete)
    assert resp.status_code == 422
    assert "Destination Port" in resp.json()["detail"]["missing"]


def test_alert_appears_in_listing(client):
    ingest_resp = client.post("/flows/ingest", json=DDOS_FLOW)
    alert_id = ingest_resp.json()["alert_id"]

    list_resp = client.get("/alerts")
    assert list_resp.status_code == 200
    alert_ids = [a["alert_id"] for a in list_resp.json()]
    assert alert_id in alert_ids

    get_resp = client.get(f"/alerts/{alert_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["predicted_label"] == "DDoS"


def test_get_flow_returns_stored_features(client):
    ingest_resp = client.post("/flows/ingest", json=BENIGN_FLOW)
    flow_id = ingest_resp.json()["flow_id"]

    resp = client.get(f"/flows/{flow_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["predicted_label"] == "BENIGN"
    assert body["features"]["Destination Port"] == 54865.0


def test_get_missing_flow_is_404(client):
    resp = client.get("/flows/999999")
    assert resp.status_code == 404
