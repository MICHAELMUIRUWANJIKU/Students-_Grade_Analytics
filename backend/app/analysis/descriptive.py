"""
Basic descriptive statistics: mean, median, mode, std, variance, range,
percentiles — overall, per-subject, and per-class.

Every function here returns plain dict/DataFrame structures (not custom
classes) so they serialize straight to JSON for the API layer.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _stats_for_series(s: pd.Series) -> dict[str, Any]:
    s = s.dropna()
    if s.empty:
        return {"n": 0}
    mode_vals = s.mode()
    return {
        "n": int(s.count()),
        "mean": round(float(s.mean()), 2),
        "median": round(float(s.median()), 2),
        "mode": round(float(mode_vals.iloc[0]), 2) if not mode_vals.empty else None,
        "std": round(float(s.std(ddof=1)), 2) if s.count() > 1 else 0.0,
        "variance": round(float(s.var(ddof=1)), 2) if s.count() > 1 else 0.0,
        "min": round(float(s.min()), 2),
        "max": round(float(s.max()), 2),
        "range": round(float(s.max() - s.min()), 2),
        "p10": round(float(s.quantile(0.10)), 2),
        "p25": round(float(s.quantile(0.25)), 2),
        "p50": round(float(s.quantile(0.50)), 2),
        "p75": round(float(s.quantile(0.75)), 2),
        "p90": round(float(s.quantile(0.90)), 2),
        "iqr": round(float(s.quantile(0.75) - s.quantile(0.25)), 2),
    }


def overall_stats(df: pd.DataFrame, score_col: str = "pct_score") -> dict[str, Any]:
    """Descriptive stats across the whole dataset (all subjects, all students)."""
    return _stats_for_series(df[score_col])


def stats_by_group(df: pd.DataFrame, group_col: str, score_col: str = "pct_score") -> dict[str, dict[str, Any]]:
    """Descriptive stats broken out by an arbitrary grouping column (subject, class, section...)."""
    out: dict[str, dict[str, Any]] = {}
    for key, sub in df.groupby(group_col, dropna=True):
        out[str(key)] = _stats_for_series(sub[score_col])
    return out


def missing_data_summary(df: pd.DataFrame) -> dict[str, Any]:
    """
    Column-by-column missing-value counts and percentages. This is the
    honesty check every report should lead with: what fraction of the
    data are we actually working with?
    """
    n = len(df)
    summary = {}
    for col in df.columns:
        n_missing = int(df[col].isna().sum())
        summary[col] = {
            "n_missing": n_missing,
            "pct_missing": round(100.0 * n_missing / n, 2) if n else 0.0,
        }
    return summary


def histogram_bins(df: pd.DataFrame, score_col: str = "pct_score", n_bins: int = 10) -> dict[str, Any]:
    """
    Precomputed histogram bin edges/counts for the frontend to render
    directly (avoids shipping raw scores to the client unnecessarily,
    which also helps with the privacy considerations in the README).
    """
    s = df[score_col].dropna()
    if s.empty:
        return {"bin_edges": [], "counts": []}
    counts, edges = np.histogram(s, bins=n_bins, range=(0, 100))
    return {
        "bin_edges": [round(float(e), 1) for e in edges],
        "counts": [int(c) for c in counts],
    }
