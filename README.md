# SentinelAI — Autonomous AI-Powered Cybersecurity Threat Detection Platform

SentinelAI is an end-to-end intrusion-detection platform: a classical ML
model classifies network traffic as benign or one of 14 attack types, a
deep-learning anomaly detector catches traffic that looks like neither, an
LLM agent drafts incident reports, and a live dashboard (behind a real
login) ties it all together — fed either by a simulated replay of a public
dataset or by **real packets captured from an actual network interface**,
auto-started the moment the admin logs in (no root for the backend itself
— see `docs/phase_9_report.md`).

Every phase of this project is documented, including the mistakes found
along the way and fixed rather than hidden — see
[Honest findings](#honest-findings-not-hidden) below, and the full
[`docs/`](docs/) folder for the complete, dated history.

## Quick start

After the one-time setup below, start the whole platform (backend +
simulated traffic + dashboard) with one command:

```bash
./run.sh --replay
```

Then open `http://localhost:5173` and sign in (`admin` / `admin` by
default). Ctrl+C stops everything it started. See
[Run the platform](#run-the-platform-phases-3-6-7-8) for the real-traffic
option and running pieces individually.

## Screenshots

| Dashboard | Threats | Analytics |
|---|---|---|
| ![Dashboard](docs/screenshots/dashboard.jpg) | ![Threats](docs/screenshots/threats.jpg) | ![Analytics](docs/screenshots/analytics.jpg) |

## What it actually does

1. **Classifies network flows** (CIC-IDS2017 schema) as `BENIGN` or one of
   14 attack types — DDoS, PortScan, Brute Force, Web Attacks, Heartbleed,
   Infiltration, and more — using a tuned **XGBoost** model
   (99.86% accuracy, 0.908 macro-F1 on a held-out test set).
2. **Flags traffic a closed-set classifier can't**: an autoencoder trained
   only on benign traffic catches flows that don't look like anything the
   classifier was trained to recognize — the "zero-day" signal a
   supervised model structurally cannot provide on its own.
3. **Explains every prediction** with SHAP — not just *what* was flagged,
   but *which specific flow features* drove that call.
4. **Drafts incident reports** with an LLM agent (Claude) — severity,
   plain-English summary, recommended action — generated on request, not
   eagerly, and cached once generated.
5. **Serves all of it over a real, authenticated API** (FastAPI + JWT
   sessions) and a **live React dashboard** — five views (Dashboard,
   Threats, Analytics, Reports, Settings), all backed by real data from
   the running system, not mock numbers.
6. **Ingests either simulated or real traffic**: a replayer streams a
   labeled dataset for demos, or a packet-capture module (`scapy`) builds
   real flow records from an actual network interface and scores them live.

## Architecture

```
                    ┌──────────────────────────────┐
dataset (replay) ──▶│                              │
                    │   FastAPI backend (JWT auth) │──▶ SQLite
real NIC (scapy)  ──▶│                              │
                    └───────────────┬──────────────┘
                                    │
                  ┌─────────────────┼──────────────────┐
                  ▼                 ▼                  ▼
         XGBoost classifier   Autoencoder         SHAP explainer
         (14 attack types)   (zero-day flag)     (on demand)
                  │                 │                  │
                  └────────┬────────┘                  │
                           ▼                            │
                   alerts table ◀─────────────────────┘
                           │
                           ▼
              LLM agent (Claude, on demand) ──▶ incident_reports
                           │
                           ▼
              React dashboard (5 views, behind login)
```

## Tech stack

| Layer | Tech |
|---|---|
| Classical ML | scikit-learn, XGBoost |
| Deep learning | PyTorch (autoencoder) |
| Explainability | SHAP |
| Agentic AI | Anthropic Claude API |
| Backend | FastAPI, SQLAlchemy, SQLite, PyJWT, bcrypt |
| Live capture | scapy (real packet capture, custom CICFlowMeter-style feature extraction) |
| Frontend | React 19, TypeScript, Tailwind CSS v4, Vite |
| Testing | pytest (69 tests), TypeScript strict mode |

## Project layout

```
dataset/        raw → processed data (see dataset/README.md)
notebooks/      01-06, the executable ML pipeline, one responsibility each
src/
  data/           discovery, loading, validation, profiling             (Phase 1)
  preprocessing/  cleaning, label encoding, feature selection, scaling   (Phase 1)
  features/       small derived-feature helpers                        (Phase 1)
  models/         one module per algorithm, each exposing build_model() (Phase 2)
  evaluation/     metrics, confusion matrices, comparison, CV, tuning   (Phase 2)
  api/            FastAPI app, routers, SQLite/SQLAlchemy models,
                  security.py (login/JWT)                       (Phases 3, 7)
  streaming/      simulated live-flow replayer                         (Phase 3)
  explainability/ SHAP TreeExplainer wrapper                           (Phase 4)
  anomaly/        autoencoder, training, inference scorer               (Phase 5)
  agent/          Anthropic client, prompts, triage/caching logic       (Phase 6)
  live_capture/   real packet capture, flow reconstruction,
                  feature extraction (scapy)                           (Phase 8)
  utils/          config loading, logging, reproducibility, shared API auth client
artifacts/      trained models, encoder, scaler, autoencoder (joblib/.pt — gitignored, regenerate via notebooks)
reports/        figures (PNG) + JSON/markdown reports from every phase
tests/          pytest unit tests — one file per src/ area, 69 tests total
frontend/       React + TypeScript + Tailwind dashboard, 5 views + login (Phase 7)
docs/           per-phase reports + the full system specification
```

## Setup (Ubuntu)

```bash
cd ~/Desktop/Projects/SentinelAI

# Project-local virtualenv — the system Python here is externally managed (PEP 668),
# so dependencies (xgboost, pytest, jupyter, ...) cannot be pip-installed system-wide.
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

# PyTorch (Phase 5), installed separately as a small CPU-only build — a
# plain `pip install torch` would pull the ~800MB CUDA-bundled default:
.venv/bin/pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0

# Register the venv as a Jupyter kernel (the notebooks expect kernel name "sentinelai")
.venv/bin/python -m ipykernel install --user --name sentinelai --display-name "Python 3 (SentinelAI)"

# Frontend (Phase 7) — separate Node toolchain, Node 22+
cd frontend && npm install && cd ..
```

Optional, for Phase 6 (LLM incident reports) to generate real reports
instead of a clean "not configured" error:

```bash
export ANTHROPIC_API_KEY=sk-...   # your own key; never commit this
```

The dashboard (Phase 7) requires login. Local-dev default:
`admin` / `admin` — **not secure**, set these before exposing the backend
beyond localhost:

```bash
export SENTINELAI_ADMIN_USERNAME=youruser
export SENTINELAI_ADMIN_PASSWORD=a-real-password
export SENTINELAI_SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
```

## Run the ML pipeline (Phases 1–2, 5)

Notebooks run in order — each one's output feeds the next:

```bash
cd notebooks
../.venv/bin/jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=sentinelai --ExecutePreprocessor.timeout=900 \
  01_dataset_exploration.ipynb \
  02_data_cleaning.ipynb \
  03_data_preprocessing.ipynb \
  04_ml_model_training.ipynb \
  05_model_evaluation.ipynb \
  06_anomaly_detection.ipynb
```

Or open them in Jupyter Lab/Notebook and run top to bottom:

```bash
.venv/bin/jupyter lab notebooks/
```

| Notebook | Produces |
|---|---|
| `01_dataset_exploration.ipynb` | EDA figures in `reports/figures/`, `reports/dataset_report/dataset_profile.json` |
| `02_data_cleaning.ipynb` | `reports/dataset_report/quality_report_{before,after}.json`, `dataset/processed/cic_ids2017_processed.csv` |
| `03_data_preprocessing.ipynb` | `artifacts/encoders/label_encoder.joblib`, `artifacts/scalers/preprocessing_pipeline.joblib`, `dataset/processed/{train,test}.csv` |
| `04_ml_model_training.ipynb` | Trained models in `artifacts/models/`, `reports/model_evaluation/*` |
| `05_model_evaluation.ipynb` | Final evaluation of the best model, `artifacts/models/model_metadata.json` |
| `06_anomaly_detection.ipynb` | `artifacts/models/autoencoder.pt` + `anomaly_metadata.json`, `reports/anomaly_detection/*` |

Note: the raw CIC-IDS2017 CSVs aren't bundled in this repo (gitignored —
it's a large public dataset). See `dataset/README.md` for where to get it.

## Run the platform (Phases 3, 6, 7, 8, 9)

**One command** (backend + frontend, optionally simulated traffic):

```bash
./run.sh              # backend + frontend only — sign in, no traffic yet
./run.sh --replay      # same, plus a simulated CIC-IDS2017 traffic replay
```

Ctrl+C stops everything `run.sh` started (it tracks each process's own
group, so the frontend's actual `vite`/node process stops too, not just
its `npm` wrapper).

**Real traffic auto-starts on login** (Phase 9) once you've run the
one-time capability setup — no manual `sudo` command needed after that:

```bash
./scripts/setup_live_capture.sh   # once; asks for your sudo password
```

This grants raw-socket capture to **one dedicated Python binary** used
only for `src/live_capture/sniffer.py` — not your system Python, not the
backend itself, which keeps running unprivileged. See
`docs/phase_9_report.md` for exactly what this does and why, and
`docs/phase_8_report.md` for the honest accuracy caveat on live traffic.
Without this setup step, login still works fine — the dashboard just
tells you capture didn't auto-start, and everything else (simulated
traffic, the rest of the UI) is unaffected.

You can also start/stop capture manually any time from the Settings view,
or run it directly yourself instead of via auto-start:

```bash
sudo .venv/bin/python -m src.live_capture.sniffer --interface wlp2s0
```

Or run each piece by hand, in separate terminals, if you'd rather:

```bash
# 1. Backend API — serves the Phase 2 model, Phase 5 anomaly detector, Phase 6 agent
.venv/bin/uvicorn src.api.main:app --host 127.0.0.1 --port 8000

# 2a. Simulated traffic — replays the CIC-IDS2017 dataset (no root needed)
PYTHONPATH=. .venv/bin/python -m src.streaming.replayer

# 2b. OR real traffic — captures your actual network (needs root)
sudo .venv/bin/python -m src.live_capture.sniffer --interface wlp2s0

# 3. Frontend dashboard
cd frontend && npm run dev
```

Then open the frontend's printed URL (typically `http://localhost:5173`)
and sign in. The API itself is browsable at `http://localhost:8000/docs`
(FastAPI's auto-generated Swagger UI — also requires logging in first via
`POST /auth/login` to get a bearer token).

## Tests

```bash
.venv/bin/python -m pytest -v
```

77 tests across data loading, preprocessing, models, the API (including
`/stats`, `/flows`, `/model/evaluation`, `/reports`, `/capture`), auth,
SHAP explainability, the anomaly detector, the agent (mocked LLM client —
no `ANTHROPIC_API_KEY` needed), live-capture feature extraction (pure
logic, hand-constructed packet sequences — no root or real traffic
needed), and the auto-start-on-login capture manager (no real subprocess
spawned in tests).

## Honest findings — not hidden

This project's working practice: when something doesn't work as expected,
document it plainly instead of quietly patching around it. A few that
surfaced during development:

- **Phase 2**: hyperparameter-tuned Random Forest/XGBoost scored *lower*
  macro-F1 than their untuned defaults — the tuning search ran on a
  300k-row subsample and didn't transfer perfectly to the full training
  set. The untuned XGBoost was shipped instead.
- **Phase 5**: the original design gated the anomaly detector's flag on
  *low classifier confidence*. Testing against synthetic
  out-of-distribution data showed XGBoost confidently (>99%) mislabels
  such data as BENIGN — gating on confidence would have silenced the
  detector on exactly the inputs it exists to catch. Fixed: the flag is
  now independent of classifier confidence.
- **Phase 8**: pointing the live-capture pipeline at a real home network,
  the classifier correctly called 100% of real traffic BENIGN — but the
  anomaly detector flagged 61% of that same real, normal traffic as
  "anomalous." Root cause: it was trained only on 2017 lab-captured
  traffic, and real 2026 traffic (plus small, unavoidable differences
  between this project's feature-extraction code and the original
  CICFlowMeter tool) looks statistically different enough to trip it. This
  is reported as a known limitation, not silently patched.

Full detail on each: `docs/phase_2_report.md`, `docs/phase_5_report.md`,
`docs/phase_8_report.md`. `docs/phase_9_report.md` documents the
capability-scoping decision behind auto-starting capture on login without
running the backend as root.

## Documentation

- [`docs/project_overview.md`](docs/project_overview.md) — architecture, scope, non-goals
- [`docs/system_specification.md`](docs/system_specification.md) — full Phase 3+ design spec
- `docs/phase_1_report.md` … `docs/phase_9_report.md` — what each phase actually produced
- [`dataset/README.md`](dataset/README.md) — about the CIC-IDS2017 dataset

## Config

All paths, the random seed, train/test split ratio, model/CV/tuning
settings, and the Phase 3–9
API/streaming/anomaly/agent/auth/live-capture/auto-start settings live in
`config.yaml` — nothing is hardcoded in notebooks or `src/`.

## Scope and non-goals

This is a portfolio-level project, not a production security product.
Deliberately out of scope: autonomous response actions (the agent drafts
reports, it never blocks traffic or touches real infrastructure),
multi-tenant auth (single-admin login only), Docker/Postgres/cloud
deployment. See `docs/project_overview.md` for the full list and the
reasoning behind each.
