from pathlib import Path

import joblib
import numpy as np
import pytest
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split

from src.evaluation.metrics import attack_recall, compute_metrics
from src.models import baseline, decision_tree, logistic_regression, random_forest


@pytest.fixture(scope="module")
def toy_data():
    X, y = make_classification(
        n_samples=500, n_features=10, n_informative=6, n_classes=3,
        n_clusters_per_class=1, weights=[0.7, 0.2, 0.1], random_state=42,
    )
    return train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)


@pytest.mark.parametrize("module", [baseline, logistic_regression, decision_tree, random_forest])
def test_model_trains_and_predicts(module, toy_data):
    X_train, X_test, y_train, y_test = toy_data
    model = module.build_model(random_state=42)

    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    assert len(predictions) == len(y_test)
    assert set(predictions).issubset(set(y_train) | set(y_test))


def test_compute_metrics_returns_expected_keys(toy_data):
    X_train, X_test, y_train, y_test = toy_data
    model = decision_tree.build_model(random_state=42)
    model.fit(X_train, y_train)
    preds = model.predict(X_test)

    metrics = compute_metrics(y_test, preds)

    for key in ["accuracy", "precision_weighted", "recall_weighted", "f1_weighted", "f1_macro"]:
        assert key in metrics
        assert 0.0 <= metrics[key] <= 1.0


def test_attack_recall_counts_only_non_benign_as_attacks():
    y_true = np.array([0, 0, 1, 2, 2])
    y_pred = np.array([0, 1, 1, 0, 2])
    recall = attack_recall(y_true, y_pred, benign_index=0)
    # 3 attack rows (indices 2,3,4) -> correctly flagged as non-benign: idx2(1->ok), idx3(0->missed), idx4(2->ok)
    assert recall == pytest.approx(2 / 3)


def test_saved_model_reloads_and_predicts_consistently(tmp_path, toy_data):
    X_train, X_test, y_train, _ = toy_data
    model = random_forest.build_model(random_state=42, n_estimators=10)
    model.fit(X_train, y_train)

    model_path: Path = tmp_path / "model.joblib"
    joblib.dump(model, model_path)
    reloaded = joblib.load(model_path)

    np.testing.assert_array_equal(model.predict(X_test), reloaded.predict(X_test))
