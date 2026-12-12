"""Data-quality checks. Every function returns plain dict/list/DataFrame data
so results can be dropped straight into a JSON/markdown report."""

import numpy as np
import pandas as pd


def check_missing(df: pd.DataFrame) -> dict:
    missing = df.isna().sum()
    missing = missing[missing > 0]
    return {col: int(count) for col, count in missing.items()}


def check_infinite(df: pd.DataFrame) -> dict:
    numeric_df = df.select_dtypes(include=[np.number])
    inf_counts = np.isinf(numeric_df).sum()
    inf_counts = inf_counts[inf_counts > 0]
    return {col: int(count) for col, count in inf_counts.items()}


def check_duplicates(df: pd.DataFrame) -> int:
    return int(df.duplicated().sum())


def check_constant_columns(df: pd.DataFrame) -> list[str]:
    numeric_df = df.select_dtypes(include=[np.number])
    nunique = numeric_df.nunique()
    return list(nunique[nunique <= 1].index)


def check_highly_correlated(df: pd.DataFrame, threshold: float = 0.95) -> list[tuple[str, str, float]]:
    numeric_df = df.select_dtypes(include=[np.number])
    corr = numeric_df.corr().abs()
    upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))

    pairs = []
    for col in upper.columns:
        correlated = upper[col][upper[col] > threshold]
        for other_col, value in correlated.items():
            pairs.append((col, other_col, round(float(value), 4)))
    return pairs


def class_distribution(df: pd.DataFrame, label_col: str = "Label") -> dict:
    counts = df[label_col].value_counts()
    return {label: int(count) for label, count in counts.items()}


def generate_quality_report(df: pd.DataFrame, label_col: str = "Label", correlation_threshold: float = 0.95) -> dict:
    return {
        "shape": {"rows": int(df.shape[0]), "columns": int(df.shape[1])},
        "missing_values": check_missing(df),
        "infinite_values": check_infinite(df),
        "duplicate_rows": check_duplicates(df),
        "constant_columns": check_constant_columns(df),
        "highly_correlated_pairs": check_highly_correlated(df, correlation_threshold),
        "class_distribution": class_distribution(df, label_col),
    }
