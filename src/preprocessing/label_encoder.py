"""Target-label encoding, saved/loadable so training and inference stay consistent."""

from pathlib import Path

import joblib
import pandas as pd
from sklearn.preprocessing import LabelEncoder

BENIGN_LABEL = "BENIGN"


def encode_labels(y: pd.Series) -> tuple[pd.Series, LabelEncoder]:
    encoder = LabelEncoder()
    y_encoded = encoder.fit_transform(y)
    return pd.Series(y_encoded, index=y.index, name=y.name), encoder


def to_binary_labels(y: pd.Series) -> pd.Series:
    """Collapse the 15-class label into BENIGN (0) vs ATTACK (1) for a secondary view."""
    return (y != BENIGN_LABEL).astype(int)


def save_encoder(encoder: LabelEncoder, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(encoder, path)
    return path


def load_encoder(path: Path) -> LabelEncoder:
    return joblib.load(path)
