"""tree_method='hist' keeps memory bounded on the ~2.57M-row dataset; sample
weights (not class_weight, which XGBClassifier doesn't support for multiclass)
are used by the caller to address class imbalance."""

from xgboost import XGBClassifier


def build_model(
    random_state: int = 42,
    n_estimators: int = 150,
    max_depth: int = 8,
    tree_method: str = "hist",
    **kwargs,
) -> XGBClassifier:
    return XGBClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        tree_method=tree_method,
        random_state=random_state,
        n_jobs=-1,
        eval_metric="mlogloss",
        **kwargs,
    )
