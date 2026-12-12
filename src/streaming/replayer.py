"""Simulated live-traffic replayer (Phase 3). Reads raw, pre-scaling flow
records from dataset/processed/cic_ids2017_processed.csv — the Phase 1
cleaned-but-unscaled output, i.e. the schema a real CICFlowMeter sensor
would hand us — samples a configurable number per class so the demo sees a
realistic mix of BENIGN and attack traffic, shuffles it, and POSTs one row
at a time to the running API's /flows/ingest at a configurable rate.

Run with: .venv/bin/python -m src.streaming.replayer
"""

import random
import time

import httpx
import pandas as pd

from src.api.deps import get_model_bundle
from src.utils.api_auth_client import login_and_get_token
from src.utils.config import PROJECT_ROOT, load_config
from src.utils.logging_config import get_logger

logger = get_logger(__name__, log_file="replayer.log")


def sample_flows(source_csv: str, feature_columns: list[str], per_class: int, seed: int) -> pd.DataFrame:
    """Scan source_csv in chunks, keeping up to `per_class` rows per label
    (reading only the needed columns, so a multi-hundred-MB file never has
    to be fully materialized in memory)."""
    usecols = feature_columns + ["Label"]
    collected: dict[str, list[pd.DataFrame]] = {}
    counts: dict[str, int] = {}

    chunksize = load_config()["data"]["chunksize"]
    for chunk in pd.read_csv(source_csv, usecols=usecols, chunksize=chunksize):
        for label, group in chunk.groupby("Label"):
            have = counts.get(label, 0)
            if have >= per_class:
                continue
            take = group.iloc[: per_class - have]
            collected.setdefault(label, []).append(take)
            counts[label] = have + len(take)

    frames = [df for parts in collected.values() for df in parts]
    sample = pd.concat(frames, ignore_index=True)
    return sample.sample(frac=1, random_state=seed).reset_index(drop=True)


def replay(base_url: str = "http://127.0.0.1:8000") -> None:
    cfg = load_config()["streaming"]
    bundle = get_model_bundle()

    source_csv = str(PROJECT_ROOT / cfg["replay_source"])
    per_class = int(cfg["sample_per_class"])
    rate = float(cfg["rate_per_second"])
    delay = 1.0 / rate if rate > 0 else 0.0

    logger.info("sampling up to %d rows/class from %s", per_class, source_csv)
    sample = sample_flows(source_csv, bundle.feature_columns, per_class, seed=random.randint(0, 10_000))
    logger.info("replaying %d flows at %.2f rows/sec", len(sample), rate)

    with httpx.Client(base_url=base_url, timeout=10.0) as client:
        token = login_and_get_token(client)
        client.headers["Authorization"] = f"Bearer {token}"

        for _, row in sample.iterrows():
            true_label = row["Label"]
            features = {c: float(row[c]) for c in bundle.feature_columns}

            resp = client.post("/flows/ingest", json=features)
            resp.raise_for_status()
            result = resp.json()

            logger.info(
                "true=%s predicted=%s confidence=%.3f alert=%s",
                true_label, result["predicted_label"], result["confidence"], result["alert_created"],
            )
            if delay:
                time.sleep(delay)


if __name__ == "__main__":
    replay()
