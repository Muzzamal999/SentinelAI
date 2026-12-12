"""Build and persist a human-readable profile of the dataset (shape, dtypes,
numeric summary, label distribution). Used by notebook 01 and by Phase 1 reports."""

import json
from pathlib import Path

import pandas as pd

from src.data.data_loader import basic_info


def profile_dataset(df: pd.DataFrame, label_col: str = "Label") -> dict:
    numeric_df = df.select_dtypes(include="number")
    describe = numeric_df.describe().to_dict()

    return {
        "basic_info": basic_info(df),
        "numeric_summary": {
            col: {stat: (None if pd.isna(val) else round(float(val), 4)) for stat, val in stats.items()}
            for col, stats in describe.items()
        },
        "label_distribution": {
            str(k): int(v) for k, v in df[label_col].value_counts().items()
        },
        "head": df.head(5).to_dict(orient="records"),
        "tail": df.tail(5).to_dict(orient="records"),
    }


def save_profile_report(profile: dict, output_path: Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2, default=str)
    return output_path
