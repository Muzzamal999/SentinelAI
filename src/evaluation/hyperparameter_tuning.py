"""RandomizedSearchCV on a stratified SUBSAMPLE of the training set (see
config.yaml: tuning.sample_size). On a 2.57M-row / 70+-feature dataset, a full
GridSearch with repeated CV folds would take hours on a 4-core/14GB machine;
a 300k-row subsample keeps the relative ranking of hyperparameter candidates
while fitting in minutes. The winning params are then used to fit the FINAL
model on the complete training set — tuning never touches the held-out test set."""

from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split

from src.evaluation.cross_validation import safe_n_splits

RF_PARAM_DIST = {
    "n_estimators": [100, 150, 200, 300],
    "max_depth": [10, 15, 20, 30, None],
    "min_samples_split": [2, 5, 10],
    "min_samples_leaf": [1, 2, 4],
}

XGB_PARAM_DIST = {
    "n_estimators": [100, 150, 200, 300],
    "max_depth": [4, 6, 8, 10],
    "learning_rate": [0.05, 0.1, 0.2, 0.3],
    "subsample": [0.7, 0.8, 1.0],
    "colsample_bytree": [0.7, 0.8, 1.0],
}


def _subsample(X, y, sample_size: int, random_state: int):
    if len(y) <= sample_size:
        return X, y
    X_sub, _, y_sub, _ = train_test_split(
        X, y, train_size=sample_size, stratify=y, random_state=random_state
    )
    return X_sub, y_sub


def tune_model(
    estimator,
    param_distributions: dict,
    X,
    y,
    sample_size: int = 300_000,
    n_iter: int = 15,
    cv: int = 3,
    scoring: str = "f1_macro",
    random_state: int = 42,
) -> RandomizedSearchCV:
    X_sub, y_sub = _subsample(X, y, sample_size, random_state)
    skf = StratifiedKFold(n_splits=safe_n_splits(y_sub, cv), shuffle=True, random_state=random_state)

    search = RandomizedSearchCV(
        estimator=estimator,
        param_distributions=param_distributions,
        n_iter=n_iter,
        scoring=scoring,
        cv=skf,
        random_state=random_state,
        # n_jobs=1: RandomForest/XGBoost already parallelize internally; see
        # the same note in cross_validation.stratified_cv_scores.
        n_jobs=1,
        refit=False,
    )
    search.fit(X_sub, y_sub)
    return search
