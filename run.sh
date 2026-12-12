#!/usr/bin/env bash
# Starts the SentinelAI platform with one command: backend API + frontend
# dashboard, and (optionally) the simulated traffic replayer.
#
# Usage:
#   ./run.sh              backend + frontend only (sign in, no traffic yet)
#   ./run.sh --replay      backend + frontend + simulated CIC-IDS2017 replay
#
# Real packet capture (src/live_capture/sniffer.py) needs `sudo` and an
# interactive password prompt, so it's never started from here — run it
# yourself in a separate terminal if you want real traffic instead:
#   sudo .venv/bin/python -m src.live_capture.sniffer --interface <iface>
#
# Ctrl+C stops everything this script started.

set -euo pipefail
set -m # job control on: each backgrounded job below gets its own process
       # group, so cleanup can kill a whole subtree (e.g. npm's actual
       # vite/node child), not just the one PID bash itself started
cd "$(dirname "${BASH_SOURCE[0]}")"

BACKEND_PORT=8000
FRONTEND_PORT=5173
REPLAY=false
[[ "${1:-}" == "--replay" ]] && REPLAY=true

if [[ ! -x .venv/bin/uvicorn ]]; then
  echo "error: .venv not set up — see README.md 'Setup (Ubuntu)' first." >&2
  exit 1
fi

PIDS=()
CLEANED_UP=false
cleanup() {
  $CLEANED_UP && return
  CLEANED_UP=true
  echo
  echo "stopping..."
  for pid in "${PIDS[@]:-}"; do
    kill -- "-${pid}" 2>/dev/null || kill "$pid" 2>/dev/null || true
  done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "==> starting backend on :${BACKEND_PORT}"
.venv/bin/uvicorn src.api.main:app --host 127.0.0.1 --port "${BACKEND_PORT}" &
PIDS+=($!)

for _ in $(seq 1 20); do
  curl -sf "http://127.0.0.1:${BACKEND_PORT}/health" >/dev/null 2>&1 && break
  sleep 0.5
done
if ! curl -sf "http://127.0.0.1:${BACKEND_PORT}/health" >/dev/null 2>&1; then
  echo "error: backend did not become healthy — check the output above." >&2
  exit 1
fi
echo "    backend is healthy"

if $REPLAY; then
  echo "==> starting simulated traffic replayer"
  PYTHONPATH=. .venv/bin/python -m src.streaming.replayer &
  PIDS+=($!)
fi

echo "==> starting frontend on :${FRONTEND_PORT}"
(cd frontend && npm run dev -- --port "${FRONTEND_PORT}") &
PIDS+=($!)

echo
echo "SentinelAI is starting. Open http://localhost:${FRONTEND_PORT} and sign in"
echo "(local-dev default: admin / admin — see README.md to change it)."
echo "Press Ctrl+C to stop everything."
echo

wait
