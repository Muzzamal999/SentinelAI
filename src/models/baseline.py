"""DummyClassifier floor: every real model must beat this."""

from sklearn.dummy import DummyClassifier


def build_model(random_state: int = 42) -> DummyClassifier:
    return DummyClassifier(strategy="most_frequent", random_state=random_state)
