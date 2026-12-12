"""Phase 7 auth tests. Exercises the real login flow (no get_current_user
override here, unlike every other test file — this is the one place that
needs the real dependency). Uses the local-dev default credentials
(admin/admin), since no SENTINELAI_ADMIN_* env vars are set in the test
environment — see src/api/security.py for why that default exists and
why it's unsafe beyond localhost."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.api.db.models import Base
from src.api.db.session import get_db
from src.api.main import app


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
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_does_not_require_auth(client):
    resp = client.get("/health")
    assert resp.status_code == 200


def test_protected_endpoint_without_token_is_401(client):
    resp = client.get("/alerts")
    assert resp.status_code == 401


def test_login_with_wrong_password_is_401(client):
    resp = client.post("/auth/login", json={"username": "admin", "password": "wrong"})
    assert resp.status_code == 401


def test_login_with_default_dev_credentials_succeeds(client):
    resp = client.post("/auth/login", json={"username": "admin", "password": "admin"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    assert len(body["access_token"]) > 20


def test_valid_token_grants_access_to_protected_endpoints(client):
    login = client.post("/auth/login", json={"username": "admin", "password": "admin"}).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}

    me = client.get("/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "admin"

    alerts = client.get("/alerts", headers=headers)
    assert alerts.status_code == 200


def test_garbage_token_is_401(client):
    resp = client.get("/alerts", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401
