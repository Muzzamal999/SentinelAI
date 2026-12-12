from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def build_comparison_table(results: dict[str, dict]) -> pd.DataFrame:
    """results: {model_name: {**metrics, 'train_time_s':..., 'predict_time_s':...}}"""
    return pd.DataFrame(results).T.reset_index().rename(columns={"index": "model"})


def plot_comparison(comparison_df: pd.DataFrame, metric: str, save_path: Path, title: str | None = None):
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(comparison_df["model"], comparison_df[metric], color="#4C72B0")
    ax.set_ylabel(metric)
    ax.set_title(title or f"Model comparison — {metric}")
    plt.xticks(rotation=30, ha="right")
    fig.tight_layout()

    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(save_path, dpi=150)
    plt.close(fig)
    return save_path


def select_best_model(comparison_df: pd.DataFrame, metric: str = "f1_macro") -> str:
    """Macro-F1 is the selection criterion: it weighs every attack class equally
    instead of being dominated by the huge BENIGN majority."""
    best_row = comparison_df.loc[comparison_df[metric].idxmax()]
    return str(best_row["model"])
