"""Phase 6 tests. All LLM calls are mocked (monkeypatch src.agent.triage
.call_agent) — no ANTHROPIC_API_KEY or network access needed to run
pytest, per docs/system_specification.md section 8."""

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.agent import triage
from src.agent.client import AgentConfigError, get_client
from src.agent.prompts import AlertContext, build_user_prompt, parse_response
from src.api.db.models import Alert, Base, Flow
from src.api.db.session import get_db
from src.api.security import get_current_user
from src.api.main import app
from src.explainability.shap_explainer import FeatureContribution

VALID_LLM_JSON = json.dumps({
    "severity": "high",
    "summary": "Sustained high-volume traffic consistent with a DDoS attack.",
    "recommended_action": "Rate-limit or block the source and monitor for recurrence.",
})

SAMPLE_CONTEXT = AlertContext(
    alert_id=317,
    predicted_label="DDoS",
    confidence=0.993,
    is_anomaly=True,
    top_features=[FeatureContribution(feature="Flow Bytes/s", shap_value=2.41, value=1823441.0)],
    similar_alert_count=3,
    lookback_minutes=60,
)


# --- prompts.py: pure functions, no mocking needed ---------------------

def test_build_user_prompt_contains_key_fields():
    prompt = build_user_prompt(SAMPLE_CONTEXT)
    assert "Alert #317" in prompt
    assert "DDoS" in prompt
    assert "99.3%" in prompt
    assert "Flow Bytes/s" in prompt
    assert "3" in prompt  # similar_alert_count
    assert "60" in prompt  # lookback_minutes
    assert "ALSO tripped" in prompt  # is_anomaly=True phrasing


def test_parse_response_valid_json():
    parsed = parse_response(VALID_LLM_JSON)
    assert parsed["severity"] == "high"
    assert "DDoS" in parsed["summary"] or "high-volume" in parsed["summary"]


def test_parse_response_extracts_json_from_markdown_fence():
    wrapped = f"Here is the report:\n```json\n{VALID_LLM_JSON}\n```\nLet me know if you need more."
    parsed = parse_response(wrapped)
    assert parsed["severity"] == "high"


def test_parse_response_raises_on_missing_key():
    bad = json.dumps({"severity": "high", "summary": "x"})
    with pytest.raises(ValueError, match="missing keys"):
        parse_response(bad)


def test_parse_response_raises_on_invalid_severity():
    bad = json.dumps({"severity": "catastrophic", "summary": "x", "recommended_action": "y"})
    with pytest.raises(ValueError, match="invalid severity"):
        parse_response(bad)


def test_parse_response_raises_on_non_json():
    with pytest.raises(ValueError):
        parse_response("not json at all")


# --- client.py: config error path ---------------------------------------

def test_get_client_raises_without_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(AgentConfigError):
        get_client()


# --- triage.py: get_or_create_report, mocked LLM, real (in-memory) DB ---

@pytest.fixture()
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = SessionLocal()
    yield session
    session.close()


def _seed_alert(db) -> Alert:
    flow = Flow(
        features_json=json.dumps({"Destination Port": 80.0}),
        predicted_label="DDoS", confidence=0.993, is_anomaly=False,
    )
    db.add(flow)
    db.flush()
    alert = Alert(flow_id=flow.id, predicted_label="DDoS", confidence=0.993, is_anomaly=False)
    db.add(alert)
    db.commit()
    return alert


def test_get_or_create_report_calls_llm_once_and_caches(db_session, monkeypatch):
    call_count = {"n": 0}

    def fake_call_agent(system_prompt, user_prompt):
        call_count["n"] += 1
        return VALID_LLM_JSON

    monkeypatch.setattr(triage, "call_agent", fake_call_agent)
    # also patch explain_flow so this test doesn't need the real model artifacts
    monkeypatch.setattr(
        triage, "explain_flow",
        lambda features, top_n=8: ("DDoS", [FeatureContribution("Flow Bytes/s", 2.41, 1823441.0)]),
    )

    alert = _seed_alert(db_session)

    report1 = triage.get_or_create_report(db_session, alert)
    report2 = triage.get_or_create_report(db_session, alert)

    assert report1.id == report2.id
    assert report1.severity == "high"
    assert call_count["n"] == 1  # second call was served from cache


def test_get_or_create_report_retries_once_then_succeeds(db_session, monkeypatch):
    responses = iter(["not valid json", VALID_LLM_JSON])
    monkeypatch.setattr(triage, "call_agent", lambda *a: next(responses))
    monkeypatch.setattr(
        triage, "explain_flow",
        lambda features, top_n=8: ("DDoS", [FeatureContribution("Flow Bytes/s", 2.41, 1823441.0)]),
    )

    alert = _seed_alert(db_session)
    report = triage.get_or_create_report(db_session, alert)
    assert report.severity == "high"


def test_get_or_create_report_raises_after_exhausting_retries(db_session, monkeypatch):
    monkeypatch.setattr(triage, "call_agent", lambda *a: "still not json")
    monkeypatch.setattr(
        triage, "explain_flow",
        lambda features, top_n=8: ("DDoS", [FeatureContribution("Flow Bytes/s", 2.41, 1823441.0)]),
    )

    alert = _seed_alert(db_session)
    with pytest.raises(triage.AgentResponseError):
        triage.get_or_create_report(db_session, alert)


# --- API-level: GET /alerts/{id}/report, mocked LLM ---------------------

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

    call_count = {"n": 0}

    def fake_call_agent(system_prompt, user_prompt):
        call_count["n"] += 1
        return VALID_LLM_JSON

    monkeypatch.setattr(triage, "call_agent", fake_call_agent)

    with TestClient(app) as test_client:
        test_client.llm_call_count = call_count  # type: ignore[attr-defined]
        yield test_client
    app.dependency_overrides.clear()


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


def test_report_endpoint_generates_and_caches(client):
    ingest_resp = client.post("/flows/ingest", json=DDOS_FLOW)
    alert_id = ingest_resp.json()["alert_id"]
    assert alert_id is not None

    resp1 = client.get(f"/alerts/{alert_id}/report")
    assert resp1.status_code == 200
    body = resp1.json()
    assert body["severity"] == "high"
    assert body["alert_id"] == alert_id

    resp2 = client.get(f"/alerts/{alert_id}/report")
    assert resp2.status_code == 200
    assert resp2.json()["generated_at"] == body["generated_at"]  # same cached row

    assert client.llm_call_count["n"] == 1


def test_report_endpoint_404_for_missing_alert(client):
    resp = client.get("/alerts/999999/report")
    assert resp.status_code == 404
