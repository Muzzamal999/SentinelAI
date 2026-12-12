"""Manages the Phase 8 live-capture sniffer as a subprocess, started
automatically on login (Phase 9) — without the main backend process (or
any system-wide Python) needing root. See scripts/setup_live_capture.sh:
one dedicated, capability-scoped copy of Python can open raw sockets;
everything else, including this manager and the rest of the API, stays an
ordinary unprivileged process.

A module-level singleton — fine for this project's single-admin, local
-machine scope (see docs/system_specification.md section 1); not designed
for multiple concurrent capture sessions."""

import os
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from src.utils.config import PROJECT_ROOT, load_config
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

_SUBPROCESS_LOG = PROJECT_ROOT / "logs" / "sniffer_subprocess.log"
_STARTUP_GRACE_SECONDS = 1.5  # time to let an immediate failure (e.g. a
# missing capability) surface before reporting "started" as success


@dataclass
class CaptureState:
    process: subprocess.Popen | None = None
    interface: str | None = None
    started_at: datetime | None = None
    last_error: str | None = None


_state = CaptureState()


def _capture_binary_path() -> Path:
    cfg = load_config()["live_capture"]
    return PROJECT_ROOT / cfg["capture_binary"]


def _is_alive() -> bool:
    if _state.process is None:
        return False
    if _state.process.poll() is None:
        return True
    # process has exited since we last checked
    _state.process = None
    return False


def status() -> dict:
    running = _is_alive()
    return {
        "running": running,
        "interface": _state.interface if running else None,
        "started_at": _state.started_at.isoformat() if running and _state.started_at else None,
        "last_error": _state.last_error,
        "capability_binary_present": _capture_binary_path().exists(),
    }


def start_capture(interface: str | None = None) -> tuple[bool, str]:
    if _is_alive():
        return True, f"already running on {_state.interface}"

    cfg = load_config()["live_capture"]
    iface = interface or cfg["default_interface"]
    binary = _capture_binary_path()

    if not binary.exists():
        message = (
            f"capability binary not found at {binary} — run "
            "scripts/setup_live_capture.sh once, then try again"
        )
        _state.last_error = message
        logger.warning(message)
        return False, message

    env = dict(os.environ)
    site_packages = PROJECT_ROOT / ".venv" / "lib" / "python3.14" / "site-packages"
    env["PYTHONPATH"] = f"{PROJECT_ROOT}:{site_packages}"

    _SUBPROCESS_LOG.parent.mkdir(parents=True, exist_ok=True)
    log_file = open(_SUBPROCESS_LOG, "a")  # noqa: SIM115 — lives as long as the subprocess

    process = subprocess.Popen(
        [str(binary), "-m", "src.live_capture.sniffer", "--interface", iface],
        cwd=str(PROJECT_ROOT),
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
    )

    time.sleep(_STARTUP_GRACE_SECONDS)
    if process.poll() is not None:
        message = (
            f"capture process exited immediately (code {process.returncode}) — "
            f"see {_SUBPROCESS_LOG.name} for details (likely a permission or "
            "interface error)"
        )
        _state.last_error = message
        logger.error(message)
        return False, message

    _state.process = process
    _state.interface = iface
    _state.started_at = datetime.now(timezone.utc)
    _state.last_error = None
    logger.info("live capture started on %s (pid=%s)", iface, process.pid)
    return True, f"started on {iface}"


def stop_capture() -> tuple[bool, str]:
    if not _is_alive():
        return True, "not running"

    process = _state.process
    assert process is not None
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)

    logger.info("live capture stopped")
    _state.process = None
    _state.interface = None
    _state.started_at = None
    return True, "stopped"
