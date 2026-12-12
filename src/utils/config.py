"""Central config loader. Every path in config.yaml is resolved against PROJECT_ROOT."""

from functools import lru_cache
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config.yaml"


@lru_cache(maxsize=1)
def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_path(key: str) -> Path:
    """Resolve a dotted path.* key from config.yaml into an absolute Path."""
    cfg = load_config()
    relative = cfg["paths"][key]
    return PROJECT_ROOT / relative


def get_random_state() -> int:
    return int(load_config()["random_state"])
