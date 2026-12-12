from sklearn.linear_model import LogisticRegression


def build_model(random_state: int = 42, max_iter: int = 1000, **kwargs) -> LogisticRegression:
    return LogisticRegression(
        max_iter=max_iter,
        random_state=random_state,
        class_weight="balanced",
        **kwargs,
    )
