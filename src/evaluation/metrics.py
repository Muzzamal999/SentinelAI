import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)


def compute_metrics(y_true, y_pred) -> dict:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_weighted": float(precision_score(y_true, y_pred, average="weighted", zero_division=0)),
        "recall_weighted": float(recall_score(y_true, y_pred, average="weighted", zero_division=0)),
        "f1_weighted": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
    }


def full_classification_report(y_true, y_pred, target_names=None) -> dict:
    return classification_report(
        y_true, y_pred, target_names=target_names, output_dict=True, zero_division=0
    )


def attack_recall(y_true, y_pred, benign_index: int) -> float:
    """Recall on the union of all attack classes — the metric that matters most
    for an IDS: a missed attack (false negative) is far costlier than a false alarm."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    attack_mask = y_true != benign_index
    if attack_mask.sum() == 0:
        return float("nan")
    correctly_flagged = (y_pred[attack_mask] != benign_index).sum()
    return float(correctly_flagged / attack_mask.sum())
