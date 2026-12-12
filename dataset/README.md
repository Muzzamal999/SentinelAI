# Dataset layout

```
dataset/
├── raw/CIC-IDS2017/     # Earliest form of the data still on disk (see note below)
├── processed/           # Pipeline output: cleaned CSV + train/test parquet
└── external/            # Reserved for any future external data sources (empty)
```

## Provenance note

The original raw CIC-IDS2017 PCAP-derived CSVs (as published by the Canadian
Institute for Cybersecurity) were deleted from this project before the
Phase 1/2 pipeline in `src/` and `notebooks/` existed. The files now in
`dataset/raw/CIC-IDS2017/` are the output of the project's first-pass
cleaning script (deduplication within each file, `inf` → `NaN`, numeric
coercion, attack-label de-mangling) — they are the earliest available form of
the data, not the untouched PCAP-derived originals. The Phase 1 notebooks
(`notebooks/01_dataset_exploration.ipynb` onward) treat this as the raw input
and are the authoritative, reproducible source for everything downstream.

## Source

CIC-IDS2017, Canadian Institute for Cybersecurity, University of New
Brunswick. 8 capture days, flow-level features extracted with CICFlowMeter.
15 classes: `BENIGN` plus 14 attack types (DoS Hulk, DDoS, PortScan, DoS
GoldenEye, FTP-Patator, DoS slowloris, DoS Slowhttptest, SSH-Patator, Bot,
Web Attack Brute Force, Web Attack XSS, Infiltration, Web Attack SQL
Injection, Heartbleed).

## Pipeline

1. `notebooks/01_dataset_exploration.ipynb` — load, inspect, EDA on raw data.
2. `notebooks/02_data_cleaning.ipynb` — quality report, cleaning, writes
   `processed/cic_ids2017_processed.csv`.
3. `notebooks/03_data_preprocessing.ipynb` — feature selection, label
   encoding, train/test split, scaling; writes `processed/train.parquet` and
   `processed/test.parquet` plus artifacts under `artifacts/`.

`processed/` and `raw/` are gitignored by default (large binary data) — see
the top-level `.gitignore`.
