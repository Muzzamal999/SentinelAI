# SentinelAI — Project Overview

**SentinelAI** is an autonomous AI-powered cybersecurity threat-detection
platform, built as a portfolio-level project. It classifies network traffic
flows (CIC-IDS2017) as benign or one of 14 attack types using classical
machine learning, flags traffic that looks like neither BENIGN nor any
known attack via a deep-learning anomaly detector, explains every
prediction with SHAP, drafts analyst-ready incident reports with an LLM
agent, and serves all of it through an API and a live dashboard.

This document covers the project as a whole; see `phase_1_report.md`
through `phase_9_report.md` for what each phase actually produced, and
`system_specification.md` for the full Phase 3+ design.

## Scope (current)

All nine phases are implemented:

| Phase | What it is | Report |
|---|---|---|
| 1 | Dataset engineering & EDA | `phase_1_report.md` |
| 2 | Classical ML detection engine (XGBoost, selected by macro-F1) | `phase_2_report.md` |
| 3 | Backend API + simulated live flow stream | `phase_3_report.md` |
| 4 | Explainability (SHAP) | `phase_4_report.md` |
| 5 | Deep learning zero-day anomaly detector (autoencoder) | `phase_5_report.md` |
| 6 | Agentic AI — LLM alert triage & incident reports | `phase_6_report.md` |
| 7 | Frontend dashboard (behind a real login) | `phase_7_report.md` |
| 8 | Live packet capture — real traffic, not replayed | `phase_8_report.md` |
| 9 | Auto-start live capture on login, without a privileged backend | `phase_9_report.md` |

**Deliberate non-goals** (confirmed with the user before building, not
oversights): autonomous response actions (the agent drafts reports, it
doesn't block IPs or touch any real infrastructure); multi-tenant auth
(Phase 7's login is single-admin, not a user-management system);
Docker/Postgres, cloud deployment (single-analyst, local-machine tool,
matching the 4-core/14GB profile this was built against); running the
backend as root (Phase 9's capability-scoped binary exists specifically to
avoid this). Real packet capture was a non-goal through Phase 7 — the
user asked for it directly, so Phase 8 adds it; see its report for the
honest accuracy caveat that came with doing so.

## Architecture

```
dataset/        raw -> processed data (see dataset/README.md)
notebooks/      01-06, the executable pipeline, one responsibility each
src/
  data/           discovery, loading, validation, profiling            (Phase 1)
  preprocessing/  cleaning, label encoding, feature selection, scaling  (Phase 1)
  features/       small derived-feature helpers                        (Phase 1)
  models/         one module per algorithm, each exposing build_model() (Phase 2)
  evaluation/     metrics, confusion matrices, comparison, CV, tuning   (Phase 2)
  api/            FastAPI app, routers, SQLite/SQLAlchemy db models,
                  security.py (login/JWT)                      (Phases 3, 7)
  streaming/      simulated live-flow replayer                         (Phase 3)
  explainability/ SHAP TreeExplainer wrapper                           (Phase 4)
  anomaly/        autoencoder, training, inference scorer               (Phase 5)
  agent/          Anthropic client, prompts, triage/caching logic       (Phase 6)
  live_capture/   real packet capture, flow reconstruction, feature
                  extraction (scapy)                                   (Phase 8)
  api/capture_manager.py  subprocess lifecycle for auto-started capture  (Phase 9)
  utils/          config loading, logging, reproducibility, shared API auth client
artifacts/      trained models, label encoder, scaler, autoencoder (joblib/.pt)
reports/        figures (PNG) + JSON/markdown reports from every phase
tests/          pytest unit tests — one file per src/ area, 77 tests total
frontend/       React + TypeScript + Tailwind dashboard, 5 views + login (Phase 7)
scripts/        one-time setup (scripts/setup_live_capture.sh, Phase 9)
tools/          gitignored — the capability-scoped Python binary that script creates
run.sh          start the whole platform with one command
```

Design choice, carried through every phase: notebooks/scripts orchestrate
and visualize; all logic that needs to be correct and testable lives in
`src/` and is covered by `tests/`. The API is a thin layer over `src/`
modules — no business logic lives in route handlers. Config (paths, random
seed, split ratios, model/anomaly/agent hyperparameters) lives in
`config.yaml`, not hardcoded.

## Runtime components (Phases 3–9)

```
src/streaming/replayer.py  --POST--\
capture_manager-launched sniffer ---->  FastAPI (src/api/, login-protected)  --> SQLite
  (simulated)      (real, auto-started        |        |
                    on login, Phase 9)   XGBoost    autoencoder (src/anomaly/)
                                         (Ph.2)         |
                                              \________/
                                                   |
                                          SHAP (src/explainability/,  on demand)
                                                   |
                                          LLM agent (src/agent/, on demand)
                                                   |
                                       frontend/ (polls the API, login screen, Phase 7)
```

Easiest: `./run.sh --replay`, then log in — real capture auto-starts too
if `scripts/setup_live_capture.sh` has been run once. Or by hand (pick one
traffic source):

```bash
.venv/bin/uvicorn src.api.main:app --host 127.0.0.1 --port 8000     # backend
PYTHONPATH=. .venv/bin/python -m src.streaming.replayer             # simulated traffic
# — or —
sudo .venv/bin/python -m src.live_capture.sniffer --interface wlp2s0 # real traffic, manual
cd frontend && npm run dev                                           # dashboard (sign in)
```

`ANTHROPIC_API_KEY` must be exported in the backend's environment for
`GET /alerts/{id}/report` to generate real reports (optional — everything
else works without it; see `phase_6_report.md`).

## Environment

- Python 3.14, project-local virtualenv at `.venv/` (the system Python is
  externally managed — see `README.md` for setup commands).
- Node 22+ for the frontend (`frontend/`, separate `npm install`).
- Machine profile this was developed and run against: 4 CPU cores, 14 GB RAM.
  This shapes several trade-offs across phases — see each phase's report.
