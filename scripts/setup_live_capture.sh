#!/usr/bin/env bash
# One-time setup for Phase 9 (auto-start live capture on login).
#
# Grants raw-socket capture permission to ONE dedicated copy of Python,
# used only for src/live_capture/sniffer.py — not your system Python, not
# the venv's own interpreter, not the rest of the backend. The backend API
# itself keeps running as your normal user; only this one binary can open
# raw sockets, and only for this one purpose.
#
# Needs sudo once, for the `setcap` line only. Re-run safely any time
# (e.g. after a Python upgrade) — it just re-copies and re-grants.
#
# To undo: sudo setcap -r tools/sentinelai-capture-python && rm tools/sentinelai-capture-python

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

if ! command -v setcap >/dev/null 2>&1; then
  echo "error: 'setcap' not found. Install it first: sudo apt install libcap2-bin" >&2
  exit 1
fi

SYSTEM_PYTHON="$(readlink -f .venv/bin/python)"
mkdir -p tools
cp "${SYSTEM_PYTHON}" tools/sentinelai-capture-python

echo "Copied ${SYSTEM_PYTHON} -> tools/sentinelai-capture-python"
echo "Granting cap_net_raw,cap_net_admin to that copy only (needs your password):"
sudo setcap cap_net_raw,cap_net_admin+eip tools/sentinelai-capture-python

echo
echo "Done. Verify:"
getcap tools/sentinelai-capture-python
echo
echo "The backend will now auto-start live capture on login (see"
echo "config.yaml: live_capture.auto_start_on_login). Your system Python and"
echo "the main .venv interpreter were not touched."
