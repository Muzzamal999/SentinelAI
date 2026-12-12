"""sklearn ColumnTransformer pipeline: median-impute + standard-scale numeric
features. Fit only on training data to avoid leakage; save with joblib so
training-time transforms are reproduced exactly at inference time."""

from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def build_preprocessing_pipeline(numeric_features: list[str]) -> ColumnTransformer:
    numeric_pipeline = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    return ColumnTransformer(
        transformers=[("numeric", numeric_pipeline, numeric_features)],
        remainder="drop",
    )


def save_pipeline(pipeline: ColumnTransformer, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, path)
    return path


def load_pipeline(path: Path) -> ColumnTransformer:
    return joblib.load(path)


def split_features_target(df: pd.DataFrame, label_col: str = "Label", drop_cols: list[str] | None = None):
    drop_cols = set(drop_cols or []) | {label_col}
    X = df.drop(columns=[c for c in drop_cols if c in df.columns])
    y = df[label_col]
    return X, y
