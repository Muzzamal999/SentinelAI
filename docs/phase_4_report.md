# Phase 4 Report — Explainability (SHAP)

_Answers "why did the model flag this flow?" for any ingested flow, on
demand. See `docs/system_specification.md` section 6._

## What was built

- **`src/explainability/shap_explainer.py`** — `shap.TreeExplainer` wrapped
  around the already-loaded XGBoost model (reuses `src/api/deps.py`'s
  singleton — no duplicate disk load). TreeExplainer is exact for tree
  ensembles, so no KernelExplainer sampling/approximation is needed.
- **`GET /flows/{flow_id}/explain?top_n=N`** — returns the top-N
  `{feature, shap_value, value}` contributions for the flow's predicted
  class, sorted by `|shap_value|` descending.

## Verification

- **`tests/test_explainability.py`** (4 tests). The key one verifies SHAP's
  core correctness property algebraically: `base_value + Σ shap_values ≈
  the model's raw margin output` for the predicted class — not just "it
  runs," but that the numbers are actually consistent with the model.
- **Live-verified** against a running server: ingested a real DDoS flow,
  called `/flows/1/explain?top_n=5`, got sensible top features
  (`min_seg_size_forward`, `Init_Win_bytes_backward`,
  `Bwd Packet Length Max`, ...) with plausible SHAP magnitudes.

## New dependencies

`shap`.

## Completion checklist

- [x] SHAP values are additively consistent with the model's own output
      (tested, not assumed).
- [x] No duplicate model loading — explainer wraps the existing singleton.
- [x] Endpoint tested both as a pure function and through the live API.
- [x] Computed on demand per flow, not precomputed for every ingested row
      (would be wasted work at stream volume — most flows are never
      inspected by an analyst).
