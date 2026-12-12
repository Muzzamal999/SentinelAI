# SentinelAI — System Specification (Phase 3+)

_Status: specification only — defines what Phases 3–7 implement. No code
in this document has been written yet. See `docs/project_overview.md` for
what's already built (Phases 1–2)._

## 1. Purpose and scope

Phases 1–2 produced a trained classifier
(`artifacts/models/xgboost.joblib`: 99.86% accuracy, 0.908 macro-F1, 0.9997
attack recall on 15 CIC-IDS2017 classes) that only existed inside a
notebook. This spec defines the system that turns it into a working,
demoable platform:

1. A backend API that serves the model against a **simulated live stream**
   of flow records.
2. An **explainability layer** (SHAP) that justifies every prediction.
3. A **deep-learning anomaly detector** that catches traffic resembling
   neither BENIGN nor any of the 15 known attack classes — the one
   capability a closed-set supervised classifier structurally cannot have.
4. An **agentic AI layer** that turns a raw alert into an analyst-ready
   incident report using an LLM.
5. A **frontend** that displays all of the above.

### Explicit non-goals

- No raw packet capture / live NIC sniffing. Ingestion is a replay of flow
  records (CIC-IDS2017-schema), not real network traffic.
- No autonomous response actions (blocking IPs, firewall changes). The
  agent drafts reports; it does not act.
- No multi-tenant auth, no cloud deployment, no Docker/Postgres. Single
  analyst, local machine (4 cores / 14GB RAM profile, same as Phases 1–2).
- No retraining or modification of the existing XGBoost/encoder/scaler
  artifacts. Everything new **loads and reuses** what's in `artifacts/`.

## 2. Architecture overview

```
                    ┌─────────────────────────┐
dataset/processed/  │   src/streaming/         │  simulated replay
test.csv ──────────>│   replayer.py            │  (configurable rate)
                    └───────────┬─────────────┘
                                │ HTTP POST (flow record)
                                v
                    ┌─────────────────────────┐
                    │   src/api/ (FastAPI)     │
                    │   POST /flows/ingest     │
                    └───────────┬─────────────┘
                                │
              ┌─────────────────┼──────────────────┐
              v                 v                   v
   ┌──────────────────┐ ┌───────────────┐  ┌──────────────────┐
   │ xgboost.joblib    │ │ src/anomaly/  │  │ SQLite: flows     │
   │ (existing, Ph.2)  │ │ autoencoder   │  │ table (raw +      │
   │ -> label + conf.  │ │ -> recon error│  │ predictions)      │
   └─────────┬─────────┘ └──────┬────────┘  └──────────────────┘
             │                  │
             └─────────┬────────┘
                        v
              non-BENIGN or anomaly?
                        │ yes
                        v
            ┌───────────────────────┐        ┌─────────────────────┐
            │ SQLite: alerts table  │<------>│ src/explainability/  │
            │                        │  SHAP  │ TreeExplainer        │
            └───────────┬────────────┘        │ GET /flows/{id}/     │
                        │ on demand                 explain          │
                        v                      └─────────────────────┘
            ┌───────────────────────┐
            │ src/agent/            │  Claude API
            │ triage + report       │  -> severity, summary,
            │ GET /alerts/{id}/     │     recommended action
            │     report            │
            └───────────┬────────────┘
                        v
            ┌───────────────────────┐
            │ SQLite: incident_      │
            │ reports table          │
            └───────────┬────────────┘
                        v
            ┌───────────────────────┐
            │ Frontend (Step 2       │  polls/SSE from
            │ template, Phase 7)     │  the API above
            └───────────────────────┘
```

Design principle carried over from Phases 1–2: **notebooks/scripts
orchestrate, `src/` holds logic that's correct and testable, `tests/`
covers it.** The API is a thin layer over `src/` modules — no business
logic lives inside FastAPI route handlers beyond request/response mapping.

## 3. New `src/` modules

```
src/
  api/
    __init__.py
    main.py            FastAPI app factory, startup: load model/encoder/
                        scaler/autoencoder once, construct DB session
    deps.py             shared dependencies (DB session, loaded-model singleton)
    schemas.py          Pydantic models (request/response), generated from
                        model_metadata.json's feature_columns/label_classes
    routers/
      flows.py          POST /flows/ingest, GET /flows/{id}
      alerts.py         GET /alerts, GET /alerts/{id}
      explain.py         GET /flows/{id}/explain
      reports.py         GET /alerts/{id}/report
      system.py           GET /health, GET /model/info
    db/
      models.py          SQLAlchemy ORM: Flow, Alert, IncidentReport
      session.py          engine/session setup (SQLite file path from config.yaml)
  streaming/
    replayer.py           reads dataset/processed/test.csv row by row at a
                          configurable rate, POSTs to /flows/ingest
  explainability/
    shap_explainer.py     SHAP TreeExplainer wrapper around the loaded
                          XGBoost model; top-N feature contributions
  anomaly/
    autoencoder.py         PyTorch autoencoder model definition
    train.py               training script (BENIGN-only), threshold selection
    scorer.py              load + score at inference time
  agent/
    client.py              Anthropic API client wrapper
    prompts.py             prompt template construction
    triage.py              trigger logic + structured-output parsing
```

Each module ships with pytest coverage in `tests/`, following the existing
pattern (`test_data_loader.py`, `test_models.py`, `test_preprocessing.py`).

## 4. Data contracts

### 4.1 Flow ingestion — `POST /flows/ingest`

Request body — one object, keys matching
`artifacts/models/model_metadata.json: feature_columns` exactly (46
fields, e.g. `"Destination Port"`, `"Flow Duration"`, ...):

```json
{
  "Destination Port": 443,
  "Flow Duration": 112485,
  "...": "...all 47 feature_columns..."
}
```

Response:

```json
{
  "flow_id": 10482,
  "predicted_label": "DDoS",
  "confidence": 0.9931,
  "is_anomaly": false,
  "alert_created": true,
  "alert_id": 317
}
```

- `predicted_label`: one of the 15 `label_classes` in
  `model_metadata.json`.
- `confidence`: max predicted-class probability from XGBoost.
- `is_anomaly`: true if the autoencoder's reconstruction error exceeds the
  stored threshold — on its own, independent of XGBoost's confidence. (The
  original design here gated this on low classifier confidence too; dropped
  during Phase 5 implementation once testing showed XGBoost predicts
  wildly out-of-distribution rows as confident BENIGN — gating on
  confidence would have silenced the detector on exactly the inputs it
  exists to catch. See section 7 for the full finding.) `is_anomaly` is a
  second, independent signal reported *alongside* `predicted_label`, not a
  replacement for it — a confidently-classified attack can legitimately
  carry `is_anomaly: true` too.
- An `Alert` row is created whenever `predicted_label != "BENIGN"` or
  `is_anomaly` is true.

### 4.2 Alerts — `GET /alerts`

Query params: `limit`, `offset`, `label` (filter), `since` (timestamp).
Returns a list of `{alert_id, flow_id, predicted_label, confidence,
is_anomaly, created_at}`.

### 4.3 Explanation — `GET /flows/{flow_id}/explain`

```json
{
  "flow_id": 10482,
  "predicted_label": "DDoS",
  "top_features": [
    {"feature": "Flow Bytes/s", "shap_value": 2.41, "value": 1823441.0},
    {"feature": "Fwd Packet Length Mean", "shap_value": 1.87, "value": 1460.0},
    "...top N, N configurable, default 8..."
  ]
}
```

### 4.4 Incident report — `GET /alerts/{alert_id}/report`

Generates on first request (not eagerly for every alert — avoids an LLM
call per flow when nobody's looking), then caches in `incident_reports`.

```json
{
  "alert_id": 317,
  "severity": "high",
  "summary": "Sustained high-volume flow consistent with a DDoS attack
               targeting port 443, 1.8M bytes/sec sustained...",
  "recommended_action": "Rate-limit or block source, correlate with
                          other alerts from the same window.",
  "generated_at": "2026-12-12T10:00:00Z"
}
```

### 4.5 System — `GET /health`, `GET /model/info`

`/model/info` echoes `model_metadata.json` plus the anomaly detector's
metadata (threshold, training date) — a single place the frontend can read
"what is this system running" from.

## 5. SQLite schema (SQLAlchemy)

```
flows
  id              INTEGER PK
  features_json   TEXT        -- the 46 raw feature values, as received
  predicted_label TEXT
  confidence      REAL
  is_anomaly      BOOLEAN
  created_at      TIMESTAMP

alerts
  id              INTEGER PK
  flow_id         INTEGER FK -> flows.id
  predicted_label TEXT
  confidence      REAL
  is_anomaly      BOOLEAN
  created_at      TIMESTAMP

incident_reports
  id              INTEGER PK
  alert_id        INTEGER FK -> alerts.id (unique)
  severity        TEXT
  summary         TEXT
  recommended_action TEXT
  generated_at    TIMESTAMP
```

DB file path comes from `config.yaml` (new `api.db_path` key, e.g.
`artifacts/sentinelai.db`), consistent with how every other path in this
project is config-driven, not hardcoded.

## 6. Explainability design (Phase 4)

- `shap.TreeExplainer(xgboost_model)` — XGBoost has a native, fast SHAP
  path (no KernelExplainer needed).
- Computed on demand per `flow_id` (not stored for every flow — SHAP on
  2M+ rows would be wasted work; most flows are never inspected by an
  analyst).
- Returns signed SHAP values for the predicted class, sorted by
  `abs(shap_value)` descending, top N (default 8, configurable).
- Verification: for a known test row, sum(shap_values) + base_value ≈ the
  model's raw margin for the predicted class (standard SHAP consistency
  check) — this becomes the pytest assertion.

## 7. Deep learning design (Phase 5) — zero-day anomaly detector

**Why**: XGBoost is a closed-set classifier — it will confidently assign
one of the 15 trained labels to *any* input, including traffic patterns it
has never seen. An autonomous system needs a second signal for "this
doesn't look like anything I was trained on."

- **Architecture**: fully-connected autoencoder, PyTorch.
  Input = 47 features (already scaled by the existing
  `preprocessing_pipeline.joblib` — the autoencoder trains on the *same*
  scaled space the XGBoost model uses, no separate preprocessing path).
  `47 -> 32 -> 16 -> 8 (bottleneck) -> 16 -> 32 -> 47`, ReLU activations,
  MSE reconstruction loss. Small by design — fast to train on CPU, matches
  the project's stated 4-core/14GB machine profile.
- **Training data**: BENIGN-only rows from the existing
  `dataset/processed/train.csv`, subsampled to 300k rows (`config.yaml:
  anomaly.train_sample_size`) — the same runtime/memory trade-off Phase 2
  already makes for CV/tuning; 1.66M BENIGN rows is unnecessary for a
  47-dim autoencoder to converge. Rationale: an autoencoder trained only on
  normal traffic reconstructs normal traffic well and anomalous traffic
  poorly, by construction.
- **Threshold**: 99th percentile of reconstruction error on a held-out
  BENIGN validation slice (`test.csv`'s BENIGN rows, 414,774 of them).
  Stored in `artifacts/models/anomaly_metadata.json` alongside architecture
  params and training date.
- **Inference-time rule — revised during implementation**: `is_anomaly` is
  flagged purely on `reconstruction_error > threshold`, **not** gated on
  XGBoost confidence as originally specified. Finding: tested the original
  confidence-gated rule against synthetic out-of-distribution rows (random
  feature values far outside any training pattern) — XGBoost assigned them
  >99% confidence BENIGN predictions (reconstruction error simultaneously
  1,000x+ the threshold). Tree ensembles extrapolate to a leaf and return a
  confident probability regardless of how far the input is from the
  training manifold; gating the anomaly flag on "classifier confidence is
  low" would have silenced the detector on exactly the inputs it exists to
  catch — the opposite of the intended effect. `is_anomaly` is reported
  *alongside* `predicted_label`, not as a replacement, so this costs
  nothing: a confidently-classified attack can carry `is_anomaly: true`
  too (and several legitimately do — see Evaluation below), without
  contradicting its label.
- **Evaluation** (real run, `train_sample_size=300000`, 30 epochs, ~3 min
  total): reconstruction error on the held-out BENIGN rows had
  mean=0.039, median=0.0051, giving a p99 threshold of 0.492 (1.0% of
  BENIGN validation rows exceed their own threshold by construction —
  confirms correct calibration). Per-class mean reconstruction error and
  flagged-rate at that threshold (`reports/anomaly_detection/
  reconstruction_error_by_class.json`):

  | Class | Mean error | Flagged rate |
  |---|---|---|
  | Web Attack XSS / SSH-Patator / FTP-Patator / SQL Injection / Web Attack Brute Force / PortScan | ≈ BENIGN (0.02–0.04) | 0% |
  | Bot | 0.039 | 1.3% |
  | DoS GoldenEye | 0.52 | 24.8% |
  | DoS Slowhttptest | 0.53 | 31.3% |
  | DDoS | 0.68 | 44.0% |
  | DoS slowloris | 0.74 | 58.7% |
  | DoS Hulk | 1.36 | 83.1% |
  | Heartbleed | 2.04 | 100% |
  | Infiltration | 86.8 | 57.1% |

  **Honest limitation, stated plainly**: the autoencoder clearly separates
  *volumetric* attacks (DoS/DDoS/Heartbleed/Infiltration — large deviations
  in flow-level statistics) from BENIGN, but gives essentially no signal
  for low-volume/stealthy attacks (credential-stuffing patators, port
  scans, web-layer attacks) whose aggregate flow statistics resemble normal
  traffic. This is expected, not a bug: those classes are exactly the ones
  XGBoost already classifies with high accuracy from supervised training,
  so the gap doesn't reduce overall detection coverage — it just means the
  autoencoder's real contribution is catching *volumetric* zero-day
  traffic, not stealthy zero-day traffic. A future iteration could narrow
  this with per-class or per-protocol baselines; out of scope here.
- **Artifacts**: `artifacts/models/autoencoder.pt`,
  `artifacts/models/anomaly_metadata.json`. Does not touch or retrain any
  Phase 1/2 artifact.

## 8. Agentic AI design (Phase 6) — LLM triage & incident reports

**Why this scope, not autonomous response**: this is a portfolio project
with no real network infrastructure to act on — a "self-blocking" demo
would be theater, not engineering. Turning a raw `{label, confidence,
SHAP features}` tuple into a clear, severity-ranked, analyst-ready
narrative is the part of "agentic" that's both genuinely useful and
honestly demonstrable here.

- **Trigger**: any alert (`predicted_label != "BENIGN"` or `is_anomaly`),
  generated lazily on first `GET /alerts/{id}/report` call, not eagerly —
  avoids one LLM call per ingested flow when the replayer is pushing
  thousands of rows and nobody's reading most of them.
- **Client**: `anthropic` Python SDK, model configurable via
  `config.yaml: agent.model` (new key), API key read from
  `ANTHROPIC_API_KEY` env var — never committed, documented as a setup
  step in README.
- **Prompt context** (built by `src/agent/prompts.py`, no model call
  inside this function — testable without a live API):
  - The alert's `predicted_label`, `confidence`, `is_anomaly`.
  - Top-8 SHAP features from `src/explainability/` (reused, not
    recomputed).
  - Count of similar alerts (`same predicted_label`) seen in the last hour,
    from the `alerts` table — gives the LLM temporal context (e.g. "this
    is the 40th DDoS alert in the last hour" vs. "first of its kind").
- **Output contract**: the LLM is asked for structured JSON
  (`severity: low|medium|high|critical`, `summary: str`,
  `recommended_action: str`). Parsing is strict — a malformed response is
  retried once, then surfaces as a 502 rather than silently storing
  garbage.
- **Storage**: `incident_reports` table, one row per `alert_id` (cached —
  repeat requests for the same alert return the stored report, don't call
  the LLM again).
- **Testing**: prompt-construction and response-parsing are pure functions
  tested with a mocked Anthropic client — no live API key needed to run
  `pytest`.

## 9. Config additions (`config.yaml`)

```yaml
api:
  host: "0.0.0.0"
  port: 8000
  db_path: "artifacts/sentinelai.db"

anomaly:
  hidden_dims: [32, 16, 8]
  epochs: 30
  batch_size: 256
  learning_rate: 0.001
  threshold_percentile: 99      # on BENIGN validation reconstruction error
  train_sample_size: 300000     # BENIGN rows used for training (see section 7)
  artifacts_path: "artifacts/models"

agent:
  model: "claude-sonnet-5-5"    # placeholder, confirm at Step 6
  lookback_minutes: 60          # "similar alerts in the last N minutes" window

streaming:
  # NOTE: must be the RAW (unscaled, string-labeled) flow schema, i.e. the
  # Phase 1 cleaned output — test.csv/train.csv are already scaled with
  # integer-encoded labels (used directly by anomaly training instead) and
  # can't be fed to /flows/ingest, which expects raw CICFlowMeter-style units.
  replay_source: "dataset/processed/cic_ids2017_processed.csv"
  sample_per_class: 20          # rows sampled per class for a balanced demo mix
  rate_per_second: 5            # simulated ingestion rate
```

`ANTHROPIC_API_KEY` is read from the environment only, never from
`config.yaml` (secrets don't belong in a committed file — this project's
`.gitignore` already excludes nothing equivalent today, so this will be
added when Step 6 lands).

## 10. New dependencies

Added to `requirements.txt` incrementally, one phase at a time (not all at
once — each step installs only what it needs):

| Phase | New packages |
|---|---|
| 3 (API) | `fastapi`, `uvicorn`, `sqlalchemy`, `httpx` (for replayer + tests) |
| 4 (XAI) | `shap` |
| 5 (DL) | `torch` (CPU build) |
| 6 (Agent) | `anthropic` |

## 11. Non-functional notes

- **Machine profile**: same 4-core/14GB assumption as Phases 1–2. SQLite
  (not Postgres) and a deliberately small autoencoder keep this true.
  Simulated streaming rate is configurable so the API isn't hammered
  harder than the DB can absorb on this hardware.
- **No duplicate model loading**: the FastAPI app loads
  `xgboost.joblib`, the encoder, scaler, and `autoencoder.pt` exactly once
  at startup (module-level singleton via `src/api/deps.py`), not per
  request.
- **Backward compatibility**: nothing in Phases 1–2 (notebooks, `src/data`,
  `src/preprocessing`, `src/models`, `src/evaluation`, existing tests) is
  modified by this work. Phase 3+ is strictly additive.

## 12. Open item carried into Step 2

Phase 7's exact frontend stack (plain HTML/JS vs. a JS framework) is
determined by which `motionsites.ai` template is picked in Step 2 — not
decided here.
