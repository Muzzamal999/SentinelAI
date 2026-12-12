"""Shared login helper for any local client that POSTs to the Phase 3 API
(the Phase 3 replayer, the Phase 8 live-capture sniffer) now that Phase 7
protects /flows/ingest. Authenticates the same way any other client would,
using the same env vars (or local-dev default) the API itself reads — see
src/api/security.py."""

import os

import httpx

from src.api.security import DEFAULT_PASSWORD, DEFAULT_USERNAME


def login_and_get_token(client: httpx.Client) -> str:
    username = os.environ.get("SENTINELAI_ADMIN_USERNAME", DEFAULT_USERNAME)
    password = os.environ.get("SENTINELAI_ADMIN_PASSWORD", DEFAULT_PASSWORD)

    resp = client.post("/auth/login", json={"username": username, "password": password})
    resp.raise_for_status()
    return resp.json()["access_token"]
