"""Row/column-level cleaning. Mojibake label fixes carried over from the
project's original preprocessing.py so the mapping stays documented in one place."""

import numpy as np
import pandas as pd

_LABEL_REPLACEMENTS = {
    "Web Attack � Brute Force": "Web Attack Brute Force",
    "Web Attack � XSS": "Web Attack XSS",
    "Web Attack � Sql Injection": "Web Attack SQL Injection",
}


def normalize_label(label) -> str:
    label = str(label).strip()
    return _LABEL_REPLACEMENTS.get(label, label)


def normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = df.columns.str.strip()
    return df


def handle_infinite_values(df: pd.DataFrame) -> pd.DataFrame:
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    df[numeric_cols] = df[numeric_cols].replace([np.inf, -np.inf], np.nan)
    return df


def drop_constant_columns(df: pd.DataFrame, columns: list[str] | None = None) -> tuple[pd.DataFrame, list[str]]:
    if columns is None:
        numeric_df = df.select_dtypes(include=[np.number])
        nunique = numeric_df.nunique()
        columns = list(nunique[nunique <= 1].index)
    return df.drop(columns=columns, errors="ignore"), columns


def drop_duplicate_rows(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop_duplicates()


def impute_missing_numeric(df: pd.DataFrame, strategy: str = "median") -> pd.DataFrame:
    """Row-level NaNs (mostly from inf->nan on *_rate columns) are imputed per
    numeric column rather than dropped, since dropping could silently remove
    whole attack classes that happen to have more NaN-prone flows."""
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    if strategy == "median":
        fill_values = df[numeric_cols].median()
    elif strategy == "mean":
        fill_values = df[numeric_cols].mean()
    else:
        raise ValueError(f"Unsupported strategy: {strategy}")
    df[numeric_cols] = df[numeric_cols].fillna(fill_values)
    return df


def clean_dataframe(df: pd.DataFrame, label_col: str = "Label") -> pd.DataFrame:
    """Full cleaning pass: column names -> label text -> inf/NaN -> duplicates -> constants."""
    df = normalize_column_names(df)

    if label_col not in df.columns:
        raise ValueError(f"Dataset is missing the '{label_col}' column")

    df[label_col] = df[label_col].map(normalize_label)
    df = handle_infinite_values(df)
    df = impute_missing_numeric(df)
    df = drop_duplicate_rows(df)
    df, dropped = drop_constant_columns(df)
    if dropped:
        import logging

        logging.getLogger(__name__).info("Dropped constant columns: %s", dropped)

    return df.reset_index(drop=True)
