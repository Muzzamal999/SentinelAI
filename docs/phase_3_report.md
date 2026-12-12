# Phase 3 Report — Backend API & Simulated Live Stream

_Serves the Phase 2 `xgboost.joblib` model over HTTP against a simulated
live flow stream. See `docs/system_specification.md` for the full design
this phase implements._

## What was built

- **`src/api/`** — FastAPI app. Model/encoder/scaler loaded exactly once at
  process startup (`src/api/deps.py`, `functools.lru_cache` singleton) — no
  per-request reload, no retraining.
- **SQLite + SQLAlchemy** (`src/api/db/`) — `flows` and `alerts` tables.
  DB path is config-driven (`config.yaml: api.db_path`), not hardcoded.
- **`src/streaming/replayer.py`** — reads `dataset/processed/
  cic_ids2017_processed.csv` (the Phase 1 cleaned-but-unscaled output —
  i.e. the schema a real CICFlowMeter sensor would hand us), samples a
  configurable number of rows per class for a balanced demo mix, shuffles,
  and POSTs them one at a time to `/flows/ingest` at a configurable rate.

## Endpoints

| Method & path | Purpose |
|---|---|
| `POST /flows/ingest` | Raw flow features in, prediction + alert-creation decision out |
| `GET /flows/{id}` | Stored flow's features + prediction |
| `GET /alerts` | List alerts (filter by `label`, `since`; paginated) |
| `GET /alerts/{id}` | Single alert |
| `GET /health` | Liveness check |
| `GET /model/info` | Echoes `model_metadata.json` |

A flow becomes an `Alert` whenever `predicted_label != "BENIGN"` (the
`is_anomaly` condition from Phase 5 also creates one, once wired in).

## Verification

- **`tests/test_api.py`** (8 tests, isolated in-memory SQLite per test):
  ingestion + classification correctness against known BENIGN/DDoS rows,
  feature-validation rejection (422 on missing/extra keys), alert creation
  and listing, 404s.
- **Live-verified against a running `uvicorn` process**, not just tests:
  ingested a real DDoS flow via `curl`, got the correct label back; ran the
  replayer against 30 real sampled flows — 27/28 known-attack rows
  correctly alerted (the one miss, a `Bot` row predicted BENIGN, matches
  the model's already-documented Phase 2 error rate, not a Phase 3 bug).

## New dependencies

`fastapi`, `uvicorn[standard]`, `sqlalchemy`, `httpx` (also used by the
replayer and tests).

## Completion checklist

- [x] API serves the existing model/encoder/scaler without retraining or
      modifying any Phase 1/2 artifact.
- [x] SQLite schema created automatically on startup, path config-driven.
- [x] Simulated replayer streams real, realistic (raw-schema) flow data.
- [x] All new endpoints tested (`tests/test_api.py`, 8/8 passing).
- [x] Verified live against a running server, not only via `TestClient`.
- [x] CORS enabled up front so Phase 7's frontend needed no backend change.
