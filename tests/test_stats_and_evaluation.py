"""Tests for the dashboard-support endpoints added alongside the
redesigned frontend: /stats, /flows (list), /model/evaluation, /reports
(list). All real-data-backed per docs/system_specification.md — no
fabricated figures."""

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.agent import triage
from src.api.db.models import Base
from src.api.db.session import get_db
from src.api.security import get_current_user
from src.api.main import app
from src.explainability.shap_explainer import FeatureContribution
from src.utils.config import PROJECT_ROOT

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
def client(monkeypatch):
    test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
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


def test_stats_empty(client):
    resp = client.get("/stats")
    assert resp.status_code == 200
    body = resp.json()
    assert body == {
        "total_flows": 0, "benign_count": 0, "attack_count": 0,
        "anomaly_count": 0, "benign_rate": 0.0,
    }


def test_stats_reflect_ingested_flows(client):
    client.post("/flows/ingest", json=BENIGN_FLOW)
    client.post("/flows/ingest", json=DDOS_FLOW)

    resp = client.get("/stats")
    body = resp.json()
    assert body["total_flows"] == 2
    assert body["benign_count"] == 1
    assert body["attack_count"] == 1
    assert body["benign_rate"] == pytest.approx(0.5)


def test_list_flows_includes_destination_port(client):
    client.post("/flows/ingest", json=DDOS_FLOW)

    resp = client.get("/flows")
    assert resp.status_code == 200
    flows = resp.json()
    assert len(flows) == 1
    assert flows[0]["destination_port"] == 80
    assert flows[0]["predicted_label"] == "DDoS"


def test_list_flows_filters_by_label(client):
    client.post("/flows/ingest", json=BENIGN_FLOW)
    client.post("/flows/ingest", json=DDOS_FLOW)

    resp = client.get("/flows?label=BENIGN")
    flows = resp.json()
    assert len(flows) == 1
    assert flows[0]["predicted_label"] == "BENIGN"


def test_model_evaluation_matches_real_report_files(client):
    resp = client.get("/model/evaluation")
    assert resp.status_code == 200
    body = resp.json()

    expected_confusion = json.loads(
        (PROJECT_ROOT / "reports/model_evaluation/false_positive_negative_analysis.json").read_text()
    )
    assert body["confusion"] == {
        "tp": expected_confusion["tp"], "fn": expected_confusion["fn"],
        "fp": expected_confusion["fp"], "tn": expected_confusion["tn"],
    }

    model_names = {row["model"] for row in body["model_comparison"]}
    assert "xgboost" in model_names
    assert "baseline" in model_names


def test_reports_list_empty_then_populated(client, monkeypatch):
    assert client.get("/reports").json() == []

    monkeypatch.setattr(triage, "call_agent", lambda *a: json.dumps({
        "severity": "high", "summary": "s", "recommended_action": "r",
    }))
    monkeypatch.setattr(
        triage, "explain_flow",
        lambda features, top_n=8: ("DDoS", [FeatureContribution("Flow Bytes/s", 2.41, 1823441.0)]),
    )

    ingest = client.post("/flows/ingest", json=DDOS_FLOW).json()
    client.get(f"/alerts/{ingest['alert_id']}/report")

    reports = client.get("/reports").json()
    assert len(reports) == 1
    assert reports[0]["alert_id"] == ingest["alert_id"]
    assert reports[0]["severity"] == "high"
