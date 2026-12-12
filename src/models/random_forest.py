from sklearn.ensemble import RandomForestClassifier


def build_model(
    random_state: int = 42,
    n_estimators: int = 150,
    max_depth: int = 20,
    n_jobs: int = -1,
    **kwargs,
) -> RandomForestClassifier:
    return RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state,
        class_weight="balanced",
        n_jobs=n_jobs,
        **kwargs,
    )
