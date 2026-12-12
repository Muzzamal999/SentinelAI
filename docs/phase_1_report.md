# Phase 1 Report — Dataset Engineering & Exploration

_Generated after running `notebooks/01_dataset_exploration.ipynb`,
`02_data_cleaning.ipynb` and `03_data_preprocessing.ipynb` end to end. Exact
figures below are read from the JSON reports those notebooks write, not
hand-typed — re-run the notebooks and this report's numbers should match
`reports/dataset_report/*.json`._

## Task 1 — Dataset inspection

- 8 CSV files discovered under `dataset/raw/CIC-IDS2017/`.
- Combined shape, dtypes, first/last records: see
  `reports/dataset_report/dataset_profile.json` and notebook 01, section 2-3.

## Task 2 — Data quality analysis

See `reports/dataset_report/quality_report_before.json` for the full,
generated numbers (missing values, duplicates, constant columns, correlated
feature pairs, class distribution).

## Task 3 — Data cleaning

Implemented in `src/preprocessing/cleaner.py`, unit-tested in
`tests/test_preprocessing.py`. Applied: column-name whitespace stripping,
mojibake label normalization, `inf`→`NaN`, per-column median imputation,
exact-duplicate-row removal, constant-column removal. Verified against
`reports/dataset_report/quality_report_after.json` — all four checks
(missing/infinite/duplicates/constants) assert to zero inside
`02_data_cleaning.ipynb` itself.

## Task 4 — EDA

Figures saved to `reports/figures/`: `class_distribution_log.png`,
`benign_vs_attack.png`, `attack_category_distribution.png`,
`missing_values.png`, `feature_distributions.png`,
`correlation_heatmap_raw.png`, `class_imbalance_post_cleaning.png`.

## Task 5 — Preprocessing pipeline

`03_data_preprocessing.ipynb`: correlation-based feature pruning (list in
`reports/dataset_report/selected_features.json`), label encoding
(`artifacts/encoders/label_encoder.joblib`,
`reports/dataset_report/label_classes.json`), one stratified 80/20 train/test
split, and a median-impute + standard-scale `ColumnTransformer` fit on the
training split only (`artifacts/scalers/preprocessing_pipeline.joblib`).

## Task 6 — Outputs

- `dataset/processed/cic_ids2017_processed.csv` — cleaned dataset.
- `dataset/processed/train.parquet`, `dataset/processed/test.parquet` —
  model-ready, scaled, encoded splits consumed directly by Phase 2.
- Reports listed above under Tasks 1-4.

## Completion checklist

- [x] Dataset loads successfully (8/8 files).
- [x] Data quality analysis runs and is saved.
- [x] Cleaning pipeline runs; post-cleaning quality asserts clean in-notebook.
- [x] EDA visualizations generated and saved.
- [x] Preprocessing pipeline runs; fit only on training data.
- [x] Processed dataset and split tables saved.
- [x] Reports explain what was done (this document + JSON reports).
- [x] Tests cover the data-processing functions (`tests/test_data_loader.py`,
  `tests/test_preprocessing.py` — 16 tests, all passing).

See `docs/dataset_documentation.md` for the dataset reference and
`dataset/README.md` for the raw-data provenance note.
