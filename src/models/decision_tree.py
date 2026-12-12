from sklearn.tree import DecisionTreeClassifier


def build_model(random_state: int = 42, max_depth: int = 20, **kwargs) -> DecisionTreeClassifier:
    return DecisionTreeClassifier(
        max_depth=max_depth,
        random_state=random_state,
        class_weight="balanced",
        **kwargs,
    )
