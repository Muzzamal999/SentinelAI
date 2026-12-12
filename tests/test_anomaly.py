"""Phase 5 tests. Uses small synthetic Gaussian data (same style as
tests/test_models.py's make_classification toy data) rather than the full
CIC-IDS2017 CSVs, so these stay fast and deterministic."""

import numpy as np
import torch

from src.anomaly.autoencoder import Autoencoder
from src.anomaly.scorer import AnomalyBundle, is_anomalous, reconstruction_error
from src.anomaly.train import (
    reconstruction_errors,
    select_threshold,
    train_autoencoder,
)

HIDDEN_DIMS = [4, 2]


def _normal_cluster(n: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.normal(loc=0.0, scale=1.0, size=(n, 6)).astype(np.float32)


def test_autoencoder_trains_and_reduces_reconstruction_error():
    X_train = _normal_cluster(400, seed=1)
    model = train_autoencoder(
        X_train, hidden_dims=HIDDEN_DIMS, epochs=20, batch_size=32, learning_rate=0.01, seed=42,
    )
    errors_after = reconstruction_errors(model, X_train)

    untrained = Autoencoder(input_dim=6, hidden_dims=HIDDEN_DIMS)
    errors_before = reconstruction_errors(untrained, X_train)

    assert errors_after.mean() < errors_before.mean()


def test_select_threshold_is_the_requested_percentile():
    errors = np.array([1.0, 2.0, 3.0, 4.0, 100.0])
    threshold = select_threshold(errors, percentile=80)
    assert threshold == np.percentile(errors, 80)


def test_reconstruction_error_separates_shifted_distribution():
    X_train = _normal_cluster(500, seed=2)
    model = train_autoencoder(
        X_train, hidden_dims=HIDDEN_DIMS, epochs=30, batch_size=32, learning_rate=0.01, seed=42,
    )

    X_val = _normal_cluster(200, seed=3)
    normal_errors = reconstruction_errors(model, X_val)
    threshold = select_threshold(normal_errors, percentile=99)

    shifted = (_normal_cluster(50, seed=4) * 5) + 20  # clearly out-of-distribution
    anomalous_errors = reconstruction_errors(model, shifted)

    assert anomalous_errors.mean() > normal_errors.mean()
    assert (anomalous_errors > threshold).mean() > 0.9


def test_autoencoder_reloads_and_scores_consistently(tmp_path):
    X_train = _normal_cluster(300, seed=5)
    model = train_autoencoder(
        X_train, hidden_dims=HIDDEN_DIMS, epochs=10, batch_size=32, learning_rate=0.01, seed=42,
    )

    weights_path = tmp_path / "autoencoder.pt"
    torch.save(model.state_dict(), weights_path)

    reloaded = Autoencoder(input_dim=6, hidden_dims=HIDDEN_DIMS)
    reloaded.load_state_dict(torch.load(weights_path, map_location="cpu"))
    reloaded.eval()

    X_test = _normal_cluster(50, seed=6)
    np.testing.assert_allclose(
        reconstruction_errors(model, X_test),
        reconstruction_errors(reloaded, X_test),
        rtol=1e-5,
    )


def test_is_anomalous_flags_purely_on_reconstruction_error():
    X_train = _normal_cluster(300, seed=7)
    model = train_autoencoder(
        X_train, hidden_dims=HIDDEN_DIMS, epochs=20, batch_size=32, learning_rate=0.01, seed=42,
    )
    threshold = select_threshold(reconstruction_errors(model, X_train), percentile=99)
    bundle = AnomalyBundle(model=model, threshold=threshold)

    normal_row = _normal_cluster(1, seed=8)[0]
    shifted_row = (_normal_cluster(1, seed=9)[0] * 5) + 20

    normal_flagged, normal_err = is_anomalous(bundle, normal_row)
    shifted_flagged, shifted_err = is_anomalous(bundle, shifted_row)

    assert normal_err == reconstruction_error(bundle, normal_row)
    assert shifted_flagged is True
    assert normal_flagged is False
