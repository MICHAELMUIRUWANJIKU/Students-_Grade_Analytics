"""
Subject-wise / student-wise performance analysis: top & bottom performers,
per-student summaries, per-subject summaries.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from .descriptive import _stats_for_series


def student_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per student: mean/median pct score, n assessments, pass rate."""
    agg_spec = {
        "n_assessments": ("pct_score", "size"),
        "mean_pct": ("pct_score", "mean"),
        "median_pct": ("pct_score", "median"),
        "std_pct": ("pct_score", "std"),
        "min_pct": ("pct_score", "min"),
        "max_pct": ("pct_score", "max"),
    }
    if "student_name" in df.columns:
        agg_spec["student_name"] = ("student_name", "first")

    agg = df.groupby("student_id").agg(**agg_spec).reset_index()
    agg["mean_pct"] = agg["mean_pct"].round(2)
    agg["median_pct"] = agg["median_pct"].round(2)
    agg["std_pct"] = agg["std_pct"].fillna(0).round(2)
    return agg


def subject_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per subject: n students, mean/median pct score, pass rate."""
    def pass_rate(sub, threshold):
        return round(100.0 * (sub["pct_score"] >= threshold).mean(), 2)

    rows = []
    for subject, sub in df.groupby("subject"):
        rows.append({
            "subject": subject,
            "n_records": len(sub),
            "n_students": sub["student_id"].nunique(),
            "mean_pct": round(float(sub["pct_score"].mean()), 2),
            "median_pct": round(float(sub["pct_score"].median()), 2),
            "std_pct": round(float(sub["pct_score"].std(ddof=1)) if len(sub) > 1 else 0.0, 2),
        })
    return pd.DataFrame(rows)


def top_bottom_performers(df: pd.DataFrame, n: int = 5, by: str = "mean_pct") -> dict[str, Any]:
    """
    Top and bottom N students overall, ranked by mean percentage score
    across all their assessments. `n` and the ranking metric are
    configurable via config.yaml's reporting.top_bottom_n.
    """
    summary = student_summary(df).sort_values(by, ascending=False)
    id_cols = [c for c in ["student_id", "student_name"] if c in summary.columns]
    cols = id_cols + ["n_assessments", "mean_pct", "median_pct", "std_pct"]
    cols = [c for c in cols if c in summary.columns]
    return {
        "top": summary.head(n)[cols].to_dict(orient="records"),
        "bottom": summary.tail(n).sort_values(by)[cols].to_dict(orient="records"),
    }


def pass_fail_rates(df: pd.DataFrame, pass_threshold_pct: float, group_col: str | None = None) -> dict[str, Any]:
    """Pass rate overall, or broken out by group_col (e.g. subject, class)."""
    if group_col is None:
        return {
            "pass_rate_pct": round(100.0 * (df["pct_score"] >= pass_threshold_pct).mean(), 2),
            "n": len(df),
        }
    out = {}
    for key, sub in df.groupby(group_col):
        out[str(key)] = {
            "pass_rate_pct": round(100.0 * (sub["pct_score"] >= pass_threshold_pct).mean(), 2),
            "n": len(sub),
        }
    return out
