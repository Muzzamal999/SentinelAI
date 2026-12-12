"""Discover and load CIC-IDS2017 CSV files without reading the whole dataset twice.

The raw per-day CSVs live in dataset/raw/CIC-IDS2017/. They were already passed
through the project's first-pass cleaning (duplicate removal, inf->nan,
numeric coercion, label de-mangling) before this module existed; it treats
them as the authoritative starting point for Phase 1.
"""

from pathlib import Path

import pandas as pd

from src.utils.config import get_path
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def discover_dataset_files(dataset_dir: Path | None = None) -> list[Path]:
    dataset_dir = dataset_dir or get_path("dataset_raw")
    files = sorted(Path(dataset_dir).glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No CSV files found under {dataset_dir}")
    return files


def load_csv(path: Path, downcast: bool = True) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip()
    if downcast:
        df = _downcast_numeric(df)
    return df


def load_all(dataset_dir: Path | None = None, downcast: bool = True) -> pd.DataFrame:
    """Load and concatenate every per-day CSV, tagging each row with its source file."""
    frames = []
    for file in discover_dataset_files(dataset_dir):
        logger.info("Loading %s", file.name)
        df = load_csv(file, downcast=downcast)
        df["source_file"] = file.stem
        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)
    logger.info("Combined dataset shape: %s", combined.shape)
    return combined


def _downcast_numeric(df: pd.DataFrame) -> pd.DataFrame:
    """float64 -> float32 and int64 -> int32 to roughly halve memory use."""
    float_cols = df.select_dtypes(include="float64").columns
    df[float_cols] = df[float_cols].astype("float32")

    int_cols = df.select_dtypes(include="int64").columns
    df[int_cols] = df[int_cols].astype("int32")

    return df


def basic_info(df: pd.DataFrame) -> dict:
    return {
        "n_rows": int(df.shape[0]),
        "n_columns": int(df.shape[1]),
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "memory_usage_mb": round(df.memory_usage(deep=True).sum() / 1_048_576, 2),
    }
