"""Training + threshold-selection logic for the Phase 5 autoencoder.
Orchestrated by notebooks/06_anomaly_detection.ipynb; kept here so it's
testable without a notebook. Trains on train.csv's already-scaled BENIGN
rows (reusing the Phase 1/3 preprocessing_pipeline.joblib's scaling — no
new transform path); thresholds on test.csv's held-out BENIGN rows."""

from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, TensorDataset

from src.anomaly.autoencoder import Autoencoder


def load_benign_scaled(
    csv_path: Path,
    feature_columns: list[str],
    benign_index: int,
    sample_size: int | None = None,
    seed: int = 42,
) -> np.ndarray:
    """csv_path points at a dataset/processed/{train,test}.csv — already
    scaled, with an integer-encoded Label column (see
    docs/system_specification.md section 7). sample_size bounds how many
    BENIGN rows are used, the same runtime trade-off Phase 2 already makes
    for CV/tuning (config.yaml: tuning.sample_size)."""
    usecols = feature_columns + ["Label"]
    df = pd.read_csv(csv_path, usecols=usecols)
    benign = df[df["Label"] == benign_index]
    if sample_size is not None and len(benign) > sample_size:
        benign = benign.sample(n=sample_size, random_state=seed)
    return benign[feature_columns].to_numpy(dtype=np.float32)


def train_autoencoder(
    X: np.ndarray,
    hidden_dims: list[int],
    epochs: int,
    batch_size: int,
    learning_rate: float,
    seed: int,
    logger=None,
) -> Autoencoder:
    torch.manual_seed(seed)
    model = Autoencoder(input_dim=X.shape[1], hidden_dims=hidden_dims)
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    loss_fn = torch.nn.MSELoss()

    loader = DataLoader(TensorDataset(torch.from_numpy(X)), batch_size=batch_size, shuffle=True)

    model.train()
    for epoch in range(epochs):
        total_loss = 0.0
        for (batch,) in loader:
            optimizer.zero_grad()
            reconstruction = model(batch)
            loss = loss_fn(reconstruction, batch)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(batch)

        if logger is not None:
            logger.info("epoch %d/%d - mse=%.6f", epoch + 1, epochs, total_loss / len(X))

    model.eval()
    return model


def reconstruction_errors(model: Autoencoder, X: np.ndarray) -> np.ndarray:
    """Per-row mean squared reconstruction error."""
    model.eval()
    with torch.no_grad():
        reconstruction = model(torch.from_numpy(X.astype(np.float32))).numpy()
    return np.mean((X - reconstruction) ** 2, axis=1)


def select_threshold(errors: np.ndarray, percentile: float) -> float:
    return float(np.percentile(errors, percentile))


def save_artifacts(
    model: Autoencoder,
    threshold: float,
    hidden_dims: list[int],
    input_dim: int,
    artifacts_path: Path,
) -> None:
    import json
    from datetime import datetime, timezone

    artifacts_path.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), artifacts_path / "autoencoder.pt")

    metadata = {
        "input_dim": input_dim,
        "hidden_dims": hidden_dims,
        "threshold": threshold,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    (artifacts_path / "anomaly_metadata.json").write_text(json.dumps(metadata, indent=2))
