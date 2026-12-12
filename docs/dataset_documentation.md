# Dataset Documentation — CIC-IDS2017

## Source

Canadian Institute for Cybersecurity, University of New Brunswick. Network
traffic captured over 5 days (Monday–Friday), with benign and attack traffic
mixed in, pre-processed into bidirectional flow features by CICFlowMeter.
See `dataset/README.md` for the provenance note specific to this project.

## Files

| File | Captures |
|---|---|
| `Monday-WorkingHours.pcap_ISCX.csv` | Benign only |
| `Tuesday-WorkingHours.pcap_ISCX.csv` | Benign + FTP-Patator, SSH-Patator |
| `Wednesday-workingHours.pcap_ISCX.csv` | Benign + DoS/Heartbleed |
| `Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv` | Benign + Web Attacks |
| `Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv` | Benign + Infiltration |
| `Friday-WorkingHours-Morning.pcap_ISCX.csv` | Benign only |
| `Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv` | Benign + PortScan |
| `Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv` | Benign + DDoS |

## Columns

78 numeric flow features (packet counts/sizes, inter-arrival times, TCP flag
counts, active/idle timing, subflow stats — the standard CICFlowMeter feature
set) plus one categorical target column, `Label`.

Exact column list, dtypes and per-column summary statistics are generated
automatically by `notebooks/01_dataset_exploration.ipynb` into
`reports/dataset_report/dataset_profile.json` — that file, not this one, is
the source of truth for current column names (CICFlowMeter's original export
used inconsistent spacing/capitalization, stripped by `src/data/data_loader.py`).

## Target classes (15)

`BENIGN`, `DoS Hulk`, `DDoS`, `PortScan`, `DoS GoldenEye`, `FTP-Patator`,
`DoS slowloris`, `DoS Slowhttptest`, `SSH-Patator`, `Bot`,
`Web Attack Brute Force`, `Web Attack XSS`, `Infiltration`,
`Web Attack SQL Injection`, `Heartbleed`.

Three of these (`Web Attack *`) were originally exported with a mojibake
replacement-character in place of an em-dash; `src/preprocessing/cleaner.py`
normalizes them explicitly rather than silently dropping or merging them.

## Known data-quality issues (see `reports/dataset_report/quality_report_before.json`
for the exact, generated numbers)

- `Flow Bytes/s` and `Flow Packets/s` are `NaN`/`inf` for zero-duration flows
  (division by zero in CICFlowMeter) — median-imputed per column.
- Several flag/bulk-rate columns are constant across the whole dataset and
  carry no signal — dropped.
- A number of feature pairs are highly correlated (>95%) by construction
  (e.g. total bytes vs. mean packet size × packet count) — pruned in
  `03_data_preprocessing.ipynb`.
- Extreme class imbalance: BENIGN dominates; several attack classes have
  fewer than 50 rows in the *entire* dataset, which limits how reliably
  per-class metrics can be estimated for them (see `phase_2_report.md`,
  Limitations).
