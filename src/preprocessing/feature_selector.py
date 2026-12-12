"""Column-selection helpers used before the pipeline's ColumnTransformer."""

import numpy as np
import pandas as pd


def select_numeric_features(df: pd.DataFrame, exclude: list[str] | None = None) -> list[str]:
    exclude = set(exclude or [])
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    return [col for col in numeric_cols if col not in exclude]


def drop_highly_correlated(df: pd.DataFrame, feature_cols: list[str], threshold: float = 0.95) -> tuple[list[str], list[str]]:
    """Greedy correlation pruning: for each correlated pair, drop the second
    column encountered so the kept set is deterministic given column order."""
    corr = df[feature_cols].corr().abs()
    upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))

    to_drop: list[str] = []
    for col in upper.columns:
        if (upper[col] > threshold).any():
            to_drop.append(col)

    kept = [col for col in feature_cols if col not in to_drop]
    return kept, to_drop
