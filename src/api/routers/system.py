import csv
import json
from functools import lru_cache

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.api.db.models import Flow
from src.api.db.session import get_db
from src.api.deps import get_model_bundle
from src.api.schemas import (
    ConfusionCountsOut,
    HealthOut,
    ModelComparisonRowOut,
    ModelEvaluationOut,
    ModelInfoOut,
    StatsOut,
)
from src.api.security import get_current_user
from src.utils.config import PROJECT_ROOT

BENIGN_LABEL = "BENIGN"

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    return HealthOut(status="ok")


@router.get("/model/info", response_model=ModelInfoOut)
def model_info(_user: str = Depends(get_current_user)) -> ModelInfoOut:
    bundle = get_model_bundle()
    meta = bundle.metadata
    return ModelInfoOut(
        model_name=meta["model_name"],
        model_type=meta["model_type"],
        selection_metric=meta["selection_metric"],
        feature_columns=meta["feature_columns"],
        label_classes=meta["label_classes"],
        final_metrics=meta["final_metrics"],
    )


@router.get("/stats", response_model=StatsOut)
def stats(db: Session = Depends(get_db), _user: str = Depends(get_current_user)) -> StatsOut:
    total = db.execute(select(func.count()).select_from(Flow)).scalar_one()
    benign = db.execute(
        select(func.count()).select_from(Flow).where(Flow.predicted_label == BENIGN_LABEL)
    ).scalar_one()
    anomaly = db.execute(
        select(func.count()).select_from(Flow).where(Flow.is_anomaly.is_(True))
    ).scalar_one()

    attack = total - benign
    benign_rate = (benign / total) if total else 0.0

    return StatsOut(
        total_flows=total,
        benign_count=benign,
        attack_count=attack,
        anomaly_count=anomaly,
        benign_rate=benign_rate,
    )


@lru_cache(maxsize=1)
def _load_model_evaluation() -> ModelEvaluationOut:
    """Reads Phase 2's already-generated evaluation reports — real numbers
    from the held-out test set, not computed from live traffic. Cached:
    these files don't change while the API process is running."""
    eval_dir = PROJECT_ROOT / "reports" / "model_evaluation"

    fpn = json.loads((eval_dir / "false_positive_negative_analysis.json").read_text())
    confusion = ConfusionCountsOut(tp=fpn["tp"], fn=fpn["fn"], fp=fpn["fp"], tn=fpn["tn"])

    comparison: list[ModelComparisonRowOut] = []
    with open(eval_dir / "model_comparison.csv", newline="") as f:
        for row in csv.DictReader(f):
            comparison.append(
                ModelComparisonRowOut(
                    model=row["model"],
                    accuracy=float(row["accuracy"]),
                    precision_weighted=float(row["precision_weighted"]),
                    recall_weighted=float(row["recall_weighted"]),
                    f1_weighted=float(row["f1_weighted"]),
                    f1_macro=float(row["f1_macro"]),
                )
            )

    return ModelEvaluationOut(confusion=confusion, model_comparison=comparison)


@router.get("/model/evaluation", response_model=ModelEvaluationOut)
def model_evaluation(_user: str = Depends(get_current_user)) -> ModelEvaluationOut:
    return _load_model_evaluation()
