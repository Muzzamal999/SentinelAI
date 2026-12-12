"""Phase 9 tests — capture_manager's subprocess-lifecycle logic and the
/capture endpoints. No real subprocess is ever spawned here: the
capability-scoped binary (scripts/setup_live_capture.sh) isn't present in
a test/CI environment, so start_capture() always takes its "not set up"
fast-fail path — which is itself exactly what should be tested."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.api import capture_manager
from src.api.capture_manager import CaptureState
from src.api.db.models import Base
from src.api.db.session import get_db
from src.api.main import app
from src.api.security import get_current_user


@pytest.fixture(autouse=True)
def reset_capture_state(monkeypatch):
    """The manager is a module-level singleton — give every test a clean
    slate regardless of execution order."""
    monkeypatch.setattr(capture_manager, "_state", CaptureState())
    yield


def test_status_when_never_started():
    s = capture_manager.status()
    assert s["running"] is False
    assert s["interface"] is None
    assert s["last_error"] is None


def test_start_fails_gracefully_when_capability_binary_missing(monkeypatch, tmp_path):
    missing = tmp_path / "does-not-exist"
    monkeypatch.setattr(capture_manager, "_capture_binary_path", lambda: missing)

    success, message = capture_manager.start_capture("wlp2s0")

    assert success is False
    assert "setup_live_capture.sh" in message
    assert capture_manager.status()["last_error"] == message
    assert capture_manager.status()["capability_binary_present"] is False


def test_stop_when_not_running_is_a_no_op():
    success, message = capture_manager.stop_capture()
    assert success is True
    assert message == "not running"


def test_capability_binary_present_reflected_in_status(tmp_path, monkeypatch):
    fake_binary = tmp_path / "sentinelai-capture-python"
    fake_binary.write_text("not a real binary")
    monkeypatch.setattr(capture_manager, "_capture_binary_path", lambda: fake_binary)

    assert capture_manager.status()["capability_binary_present"] is True


# --- API level ---------------------------------------------------------

@pytest.fixture()
def client():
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


def test_capture_status_endpoint(client):
    resp = client.get("/capture/status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["running"] is False
    assert "capability_binary_present" in body


def test_capture_start_endpoint_reports_failure_without_binary(client, monkeypatch, tmp_path):
    missing = tmp_path / "does-not-exist"
    monkeypatch.setattr(capture_manager, "_capture_binary_path", lambda: missing)

    resp = client.post("/capture/start", json={"interface": "wlp2s0"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is False
    assert "setup_live_capture.sh" in body["message"]


def test_capture_stop_endpoint(client):
    resp = client.post("/capture/stop")
    assert resp.status_code == 200
    assert resp.json() == {"success": True, "message": "not running"}


def test_login_reports_capture_auto_start_outcome(client, monkeypatch, tmp_path):
    missing = tmp_path / "does-not-exist"
    monkeypatch.setattr(capture_manager, "_capture_binary_path", lambda: missing)

    resp = client.post("/auth/login", json={"username": "admin", "password": "admin"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["capture_auto_started"] is False
    assert "setup_live_capture.sh" in body["capture_message"]
