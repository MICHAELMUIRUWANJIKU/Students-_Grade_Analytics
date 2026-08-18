"""
Comparative analysis: class/section/school-level comparisons, z-scores,
and normalized (0-100 rescaled per subject) scores.

Z-scores are computed WITHIN subject (a 70% in a hard subject and a 70%
in an easy subject aren't equivalent) — this is the standard approach for
comparing performance across assessments with different difficulty.
"""
from __future__ import annotations

import pandas as pd


def add_zscores(df: pd.DataFrame) -> pd.DataFrame:
    """Adds a 'z_score' column: (score - subject_mean) / subject_std, per subject."""
    df = df.copy()
    stats = df.groupby("subject")["pct_score"].transform(lambda s: (s - s.mean()) / s.std(ddof=1) if s.std(ddof=1) > 0 else 0.0)
    df["z_score"] = stats.round(3)
    return df


def group_comparison(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """
    Compares performance across values of group_col (e.g. 'class', 'section').
    Returns mean pct, std, n, and rank.
    """
    rows = []
    for key, sub in df.groupby(group_col):
        rows.append({
            group_col: key,
            "n_records": len(sub),
            "n_students": sub["student_id"].nunique(),
            "mean_pct": round(float(sub["pct_score"].mean()), 2),
            "std_pct": round(float(sub["pct_score"].std(ddof=1)) if len(sub) > 1 else 0.0, 2),
        })
    result = pd.DataFrame(rows).sort_values("mean_pct", ascending=False).reset_index(drop=True)
    result["rank"] = result.index + 1
    return result


def normalized_scores(df: pd.DataFrame) -> pd.DataFrame:
    """
    Min-max normalizes pct_score to 0-100 WITHIN each subject, so the
    hardest and easiest subjects become comparable on the same scale.
    Distinct from z-score: this preserves a bounded 0-100 range, which is
    often more intuitive for non-technical report readers.
    """
    df = df.copy()

    def _norm(s: pd.Series) -> pd.Series:
        rng = s.max() - s.min()
        if rng == 0:
            return pd.Series(50.0, index=s.index)  # everyone tied -> midpoint
        return (s - s.min()) / rng * 100.0

    df["normalized_score"] = df.groupby("subject")["pct_score"].transform(_norm).round(2)
    return df
