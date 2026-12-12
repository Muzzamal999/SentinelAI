"""Single-admin authentication (Phase 7). This is deliberately simple —
one configured admin account, no registration, no multi-tenancy — matching
the project's stated scope (a single-analyst local tool, not a
multi-tenant product; see docs/system_specification.md section 1).

Credentials come from environment variables, never from config.yaml or
source:
  SENTINELAI_ADMIN_USERNAME   (default: "admin")
  SENTINELAI_ADMIN_PASSWORD   (default: "admin" — a LOCAL-DEV-ONLY default;
                               see README.md for why and how to change it)
  SENTINELAI_SECRET_KEY       (default: a random key generated once per
                               process start — sessions don't survive a
                               backend restart unless this is set explicitly)
"""

import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.utils.config import load_config
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "admin"

_bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache(maxsize=1)
def _secret_key() -> str:
    key = os.environ.get("SENTINELAI_SECRET_KEY")
    if key:
        return key
    logger.warning(
        "SENTINELAI_SECRET_KEY not set — generating a random session key for "
        "this process. Existing sessions will be invalidated on restart. "
        "Set it explicitly for persistent sessions across restarts."
    )
    return secrets.token_hex(32)


@lru_cache(maxsize=1)
def _admin_credentials() -> tuple[str, str]:
    """Returns (username, bcrypt_hash). Hashing happens once per process,
    not per login attempt."""
    username = os.environ.get("SENTINELAI_ADMIN_USERNAME", DEFAULT_USERNAME)
    password = os.environ.get("SENTINELAI_ADMIN_PASSWORD")

    if not password:
        logger.warning(
            "SENTINELAI_ADMIN_PASSWORD not set — using the local-dev default "
            "('admin'/'admin'). This is NOT secure. Set SENTINELAI_ADMIN_USERNAME "
            "and SENTINELAI_ADMIN_PASSWORD before exposing this beyond localhost."
        )
        password = DEFAULT_PASSWORD

    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    return username, password_hash


def verify_credentials(username: str, password: str) -> bool:
    expected_username, password_hash = _admin_credentials()
    if username != expected_username:
        return False
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def create_access_token(username: str) -> tuple[str, int]:
    cfg = load_config()["auth"]
    expiry_minutes = int(cfg["token_expiry_minutes"])

    now = datetime.now(timezone.utc)
    payload = {"sub": username, "iat": now, "exp": now + timedelta(minutes=expiry_minutes)}
    token = jwt.encode(payload, _secret_key(), algorithm=cfg["jwt_algorithm"])
    return token, expiry_minutes * 60


def decode_access_token(token: str) -> str:
    """Returns the username. Raises jwt exceptions on invalid/expired tokens."""
    cfg = load_config()["auth"]
    payload = jwt.decode(token, _secret_key(), algorithms=[cfg["jwt_algorithm"]])
    return payload["sub"]


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> str:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        return decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
