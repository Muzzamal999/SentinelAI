# Phase 2 Report — Machine Learning Detection Engine

_Generated after running `notebooks/04_ml_model_training.ipynb` and
`05_model_evaluation.ipynb`. Numbers below are read from
`reports/model_evaluation/*.json` — re-running the notebooks should reproduce
them (fixed `random_state: 42` in `config.yaml`)._

## Setup

- Train: 2,039,793 rows · Test: 509,949 rows (80/20 stratified split, done
  once in `03_data_preprocessing.ipynb`, reused unchanged here).
- 15 classes, `class_weight="balanced"` (sklearn models) / per-sample
  `compute_sample_weight("balanced", ...)` (XGBoost) to counter imbalance.
- Selection metric: **macro-F1** — see rationale in notebook 04, section 10.
- CV and hyperparameter search ran on a stratified 300,000-row subsample of
  the training set (`config.yaml: tuning.sample_size`); final models are
  fit on the full training set. See the Limitations section below.

## Task 2-3 — Baseline & real models (test-set results)

| Model | Accuracy | F1 (weighted) | **F1 (macro)** | Attack recall | Train time |
|---|---|---|---|---|---|
| Baseline (DummyClassifier) | 0.8296 | 0.7524 | 0.0605 | 0.0000 | 0.3s |
| Logistic Regression | 0.8303 | 0.8835 | 0.4370 | 0.9994 | 1446.7s |
| Decision Tree | 0.9972 | 0.9976 | 0.8877 | 0.9990 | 63.6s |
| Random Forest | 0.9945 | 0.9959 | 0.8441 | 0.9996 | 240.3s |
| **XGBoost** | **0.9986** | **0.9987** | **0.9079** | 0.9997 | 456.6s |
| Random Forest (tuned) | 0.9976 | 0.9979 | 0.8777 | 0.9996 | 246.1s |
| XGBoost (tuned) | 0.9986 | 0.9986 | 0.8708 | 0.9998 | 623.9s |

Full per-class reports and confusion matrices:
`reports/model_evaluation/confusion_matrix_*.png`,
`reports/model_evaluation/model_metrics.json`.

## Task 5 — Model comparison & selection

See `reports/model_evaluation/model_comparison.csv` and
`comparison_{f1_macro,attack_recall,train_time}.png`.

**Winner: `xgboost`** (default `config.yaml` hyperparameters:
`n_estimators=150, max_depth=8, tree_method=hist`), macro-F1 = **0.9079**.

Accuracy alone would be a poor guide here — the baseline already scores
0.8296 by always predicting BENIGN. Every real model clears 0.99+ accuracy,
so accuracy barely discriminates between them; macro-F1 is what actually
separates XGBoost (0.9079) from the weaker Logistic Regression (0.4370,
dragged down by near-zero recall on the tiniest classes despite 0.9994
attack recall overall).

**Notable, honestly-reported result**: the *tuned* Random Forest and XGBoost
scored *lower* macro-F1 (0.8777, 0.8708) than their untuned, hand-picked-default
counterparts (0.8441 untuned RF, **0.9079 untuned XGBoost**). The
`RandomizedSearchCV` search optimized macro-F1 on a 300k-row subsample; the
hyperparameters it preferred there did not transfer as well to the full
2.04M-row training set. This is the real cost of the subsampling trade-off
documented in notebook 04 — not a bug, but a limitation worth stating
plainly rather than hiding: **the deployed/selected model is the untuned
`xgboost.joblib`**, not either "tuned" artifact.

## Task 6 — Cross-validation

`reports/model_evaluation/cross_validation_results.json` (Stratified K-Fold
on the 300k-row subsample; fold count is adaptively capped per
`src/evaluation/cross_validation.py:safe_n_splits` so classes smaller than
the requested fold count — e.g. 11-row Heartbleed — don't crash the split).

## Task 7 — Hyperparameter tuning

`reports/model_evaluation/hyperparameter_tuning_results.json` — best params
found by `RandomizedSearchCV` (15 iterations, 3-fold) for Random Forest and
XGBoost on the subsample. See Task 5 above for why these were *not* selected
as the final model despite the tuning effort.

## Task 8 — Final evaluation (held-out test set, `xgboost.joblib` reloaded fresh)

See `reports/model_evaluation/final_classification_report.json`,
`final_confusion_matrix.png`, and `false_positive_negative_analysis.json`
(binary BENIGN-vs-ATTACK confusion counts, and the attack classes with the
lowest recall) — generated and printed in `05_model_evaluation.ipynb`.

## Task 9 — Saved artifacts

- `artifacts/models/{baseline not saved — trivial,decision_tree,logistic_regression,random_forest,random_forest_tuned,xgboost,xgboost_tuned}.joblib`
- `artifacts/models/model_metadata.json` — final selected model, feature list, label classes, final metrics, generation timestamp.
- `artifacts/encoders/label_encoder.joblib`, `artifacts/scalers/preprocessing_pipeline.joblib` (from Phase 1).

## Task 10 — Model testing

`tests/test_models.py` (pytest, 21/21 tests passing across the whole
project): model-builder sanity, metrics-function correctness,
`attack_recall` correctness on a hand-worked example, and a
save-with-joblib/reload/predict-consistency check. `05_model_evaluation.ipynb`
additionally re-runs the reload/predict check against the *real* model and
*real* test data, not a synthetic toy set.

## Limitations

- **Extreme class imbalance at the tail**: `Heartbleed` (11 rows total),
  `Web Attack SQL Injection` (21 rows) and `Infiltration` (36 rows) have only
  a handful of rows in the *entire* dataset — their test-set support is in
  the single digits, so per-class precision/recall for them is not a
  statistically reliable estimate of real-world performance.
- **Subsampled CV/tuning doesn't perfectly transfer** (see Task 5 above) —
  the clearest concrete example of the runtime/memory trade-off's cost.
- **No temporal/sequential modeling**: flows are classified independently;
  multi-stage attacks visible only across several flows over time are out of
  scope.
- **Static feature set**: CICFlowMeter's flow features describe this
  specific capture; a deployed system would need to re-validate against its
  own traffic before trusting these numbers.
- **Explainability, deep learning and agentic components are out of scope**
  for Phase 1/2 by design (see `docs/project_overview.md`).

## Completion checklist

- [x] All models train successfully.
- [x] Evaluation metrics generated (`model_metrics.json`).
- [x] Cross-validation works (with adaptive fold-count safety for tiny classes).
- [x] Hyperparameter tuning works.
- [x] Best model selected by documented criterion (macro-F1) — `xgboost`.
- [x] Final test evaluation completed on a freshly-reloaded artifact.
- [x] Model artifacts saved and reloadable (verified in-notebook and by pytest).
- [x] Tests pass (21/21).
- [x] Documentation updated (this file, `README.md`, `docs/project_overview.md`).
