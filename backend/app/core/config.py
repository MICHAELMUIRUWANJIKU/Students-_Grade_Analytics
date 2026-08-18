"""
Loads config.yaml into a plain Python object.

WHY a dataclass-free dict-based loader?
Non-experts edit config.yaml, not this file. Keeping this loader dumb
(just YAML -> dict, with a couple of validation checks) means the config
schema lives in ONE place (config.yaml's comments) instead of being
duplicated across a bunch of Python classes that would need to stay in
sync with it.
"""
from __future__ import annotations

import functools
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config.yaml"


class ConfigError(ValueError):
    """Raised when config.yaml is missing required keys or is malformed."""


@functools.lru_cache(maxsize=8)
def load_config(path: str | Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """
    Load and lightly validate config.yaml.

    Cached (lru_cache) so we don't re-parse the YAML file on every request;
    call `load_config.cache_clear()` in tests if you need to reload after
    editing the file on disk.
    """
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"Config file not found at {path}")

    with open(path, "r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)

    _validate(cfg)
    return cfg


def _validate(cfg: dict[str, Any]) -> None:
    required_top_level = [
        "column_mapping",
        "grade_boundaries",
        "pass_threshold_pct",
        "fairness",
        "outliers",
        "clustering",
        "predictive_model",
        "privacy",
        "reporting",
    ]
    missing = [k for k in required_top_level if k not in cfg]
    if missing:
        raise ConfigError(f"config.yaml is missing required section(s): {missing}")

    grades = cfg["grade_boundaries"]
    pcts = [g["min_pct"] for g in grades]
    if pcts != sorted(pcts, reverse=True):
        raise ConfigError("grade_boundaries must be sorted descending by min_pct")
