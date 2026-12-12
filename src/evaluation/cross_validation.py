import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_val_score


def safe_n_splits(y, requested: int) -> int:
    """CIC-IDS2017 has classes with single-digit row counts (e.g. Heartbleed).
    StratifiedKFold requires every class to have >= n_splits members, so cap
    the requested fold count at the smallest class's size (never below 2)."""
    smallest_class_count = int(pd.Series(y).value_counts().min())
    return max(2, min(requested, smallest_class_count))


def stratified_cv_scores(model, X, y, cv: int = 5, scoring: str = "f1_macro", random_state: int = 42) -> dict:
    n_splits = safe_n_splits(y, cv)
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    # n_jobs=1 here: RandomForest/XGBoost already parallelize internally
    # (n_jobs=-1 on the estimator) — parallelizing folds too would oversubscribe
    # this machine's 4 cores rather than speed things up.
    scores = cross_val_score(model, X, y, cv=skf, scoring=scoring, n_jobs=1)
    return {
        "scoring": scoring,
        "folds": n_splits,
        "requested_folds": cv,
        "scores": [float(s) for s in scores],
        "mean": float(np.mean(scores)),
        "std": float(np.std(scores)),
    }
