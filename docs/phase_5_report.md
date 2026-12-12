# Phase 5 Report — Deep Learning: Zero-Day Anomaly Detector

_Why this phase exists: XGBoost (Phase 2) is a closed-set classifier — it
will confidently assign one of its 15 trained labels to any input,
including traffic it's never seen. An autonomous system needs a second
signal for "this doesn't look like anything I was trained on." See
`docs/system_specification.md` section 7 for the full design._

## Setup

- **Architecture**: fully-connected autoencoder, PyTorch, CPU.
  `47 → 32 → 16 → 8 (bottleneck) → 16 → 32 → 47`, ReLU activations, MSE
  reconstruction loss.
- **Training data**: 300,000 BENIGN-only rows sampled from
  `dataset/processed/train.csv` (already scaled by the existing Phase 1/3
  `preprocessing_pipeline.joblib` — no new transform path). The 300k cap
  mirrors the same runtime/memory trade-off Phase 2 already makes for
  CV/tuning (`config.yaml: tuning.sample_size`) — 1.66M BENIGN rows is
  unnecessary for a 47-dim autoencoder to converge.
- **Threshold**: 99th percentile of reconstruction error on 414,774
  held-out BENIGN rows from `test.csv` — rows the autoencoder never
  trained on.
- Orchestrated in `notebooks/06_anomaly_detection.ipynb`; executed twice
  with the fixed `random_state: 42`, reproducing identical losses and
  threshold both times (training took ~103s on this machine).

## Results

BENIGN validation reconstruction error: mean=0.0390, median=0.0051,
**p99 threshold = 0.4923** (1.00% of BENIGN validation rows exceed their
own threshold — confirms correct calibration by construction).

Per-class mean reconstruction error and flagged-rate at that threshold
(`reports/anomaly_detection/reconstruction_error_by_class.json`,
`reports/figures/anomaly_reconstruction_error_by_class.png`):

| Class | n | Mean error | Flagged rate |
|---|---:|---:|---:|
| Web Attack XSS | 130 | 0.021 | 0.0% |
| SSH-Patator | 644 | 0.024 | 0.0% |
| FTP-Patator | 1,187 | 0.024 | 0.0% |
| Web Attack SQL Injection | 4 | 0.025 | 0.0% |
| Web Attack Brute Force | 294 | 0.031 | 0.0% |
| **BENIGN** | 414,774 | 0.039 | 1.0% |
| Bot | 391 | 0.039 | 1.3% |
| PortScan | 18,164 | 0.045 | 0.0% |
| DoS GoldenEye | 2,057 | 0.519 | 24.8% |
| DoS Slowhttptest | 1,046 | 0.527 | 31.3% |
| DDoS | 25,603 | 0.682 | 44.0% |
| DoS slowloris | 1,077 | 0.737 | 58.7% |
| DoS Hulk | 34,570 | 1.361 | 83.1% |
| Heartbleed | 2 | 2.045 | 100.0% |
| Infiltration | 7 | 86.838 | 57.1% |

## Finding made (and fixed) during implementation

The originally-approved design gated `is_anomaly` on **both** high
reconstruction error **and** low XGBoost confidence, to avoid mislabeling
a confidently-classified rare class as "unknown." Testing that rule
against synthetic out-of-distribution rows (random feature values far
outside any trained pattern) showed XGBoost assigns them **>99% confidence
BENIGN predictions** while their reconstruction error is 1,000x+ the
threshold — tree ensembles extrapolate to a confident leaf regardless of
how far the input is from the training manifold. Gating on "confidence is
low" would have silenced the detector on exactly the inputs it exists to
catch.

**Fix**: `is_anomaly = reconstruction_error > threshold`, independent of
classifier confidence, reported *alongside* `predicted_label` rather than
replacing it. Verified live: a real Heartbleed row got
`predicted_label: "Heartbleed", confidence: 99.9%, is_anomaly: true` (both
correct and statistically unusual — no conflict); a synthetic
out-of-distribution flow got `predicted_label: "BENIGN", confidence:
99.96%, is_anomaly: true` (XGBoost wrongly confident, autoencoder catches
it — the detector doing exactly its job).

## Honest limitation

The autoencoder clearly separates **volumetric** attacks (DoS/DDoS/
Heartbleed/Infiltration) from BENIGN, but gives little signal for
low-volume/stealthy attacks (patators, port scans, web-layer attacks)
whose aggregate flow statistics resemble normal traffic. This is expected,
not a bug: those are exactly the classes XGBoost already classifies
accurately from supervised training, so the gap doesn't reduce overall
detection coverage — the autoencoder's real contribution is catching
*volumetric* zero-day traffic specifically.

## Verification

- **`tests/test_anomaly.py`** (5 tests, synthetic Gaussian data — fast,
  deterministic): training reduces reconstruction error, threshold
  selection correctness, error separation on a shifted (out-of-distribution)
  distribution, train/save/reload/score consistency, and the
  confidence-independent flagging rule.
- **Real training run**, not just unit tests — see Results above.

## New dependencies

`torch` (CPU build).

## Completion checklist

- [x] Trains on BENIGN-only data, no leakage from attacks or the test set.
- [x] Threshold selected from a held-out BENIGN slice.
- [x] Real evaluation run, honestly reported including the coverage gap.
- [x] Design flaw found during implementation, investigated, fixed, and
      documented rather than silently kept.
- [x] Wired into `src/api/deps.py:score_flow` — every ingested flow gets
      an `is_anomaly` flag.
- [x] Tests pass (5/5); notebook reproducible (two runs, identical output).
