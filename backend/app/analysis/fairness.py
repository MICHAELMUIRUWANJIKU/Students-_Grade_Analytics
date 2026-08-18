"""
Equity / fairness analysis: compares outcomes across subgroups (e.g.
gender, socio-economic status) and flags gaps for human review.

IMPORTANT — this module deliberately does NOT conclude "bias exists".
It surfaces descriptive gaps (mean/median/pass-rate differences and a
standardized effect size) above a configurable threshold. Root-causing
a gap (curriculum, access, assessment design, sampling artifacts, etc.)
requires human judgment and context this tool doesn't have. See the
"Equity/Fairness" section of the README for the full caveat.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _cohens_d(a: pd.Series, b: pd.Series) -> float | None:
    """Standardized mean difference (pooled std). NaN-safe."""
    a, b = a.dropna(), b.dropna()
    if len(a) < 2 or len(b) < 2:
        return None
    pooled_std = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
    if pooled_std == 0:
        return 0.0
    return float((a.mean() - b.mean()) / pooled_std)


def subgroup_analysis(
    df: pd.DataFrame,
    attribute: str,
    pass_threshold_pct: float,
    flag_threshold_pct_points: float,
    min_group_size: int,
) -> dict[str, Any]:
    """
    For one protected attribute column, computes mean/median pct score and
    pass rate per subgroup, then flags the largest pairwise gap if it
    exceeds flag_threshold_pct_points.
    """
    if attribute not in df.columns:
        return {"attribute": attribute, "available": False}

    groups = {}
    for key, sub in df.groupby(attribute):
        if sub["student_id"].nunique() < min_group_size:
            continue  # too small to report on reliably or safely (privacy)
        groups[str(key)] = {
            "n_students": int(sub["student_id"].nunique()),
            "n_records": len(sub),
            "mean_pct": round(float(sub["pct_score"].mean()), 2),
            "median_pct": round(float(sub["pct_score"].median()), 2),
            "pass_rate_pct": round(100.0 * (sub["pct_score"] >= pass_threshold_pct).mean(), 2),
        }

    if len(groups) < 2:
        return {"attribute": attribute, "available": True, "groups": groups,
                "note": "fewer than 2 groups met min_group_size — no comparison possible"}

    # Largest pairwise mean-score gap.
    names = list(groups.keys())
    max_gap, max_pair = 0.0, None
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            gap = abs(groups[names[i]]["mean_pct"] - groups[names[j]]["mean_pct"])
            if gap > max_gap:
                max_gap, max_pair = gap, (names[i], names[j])

    effect_size = None
    if max_pair:
        a = df.loc[df[attribute] == max_pair[0], "pct_score"]
        b = df.loc[df[attribute] == max_pair[1], "pct_score"]
        effect_size = _cohens_d(a, b)

    flagged = max_gap >= flag_threshold_pct_points

    return {
        "attribute": attribute,
        "available": True,
        "groups": groups,
        "largest_gap_pct_points": round(max_gap, 2),
        "largest_gap_pair": max_pair,
        "effect_size_cohens_d": round(effect_size, 3) if effect_size is not None else None,
        "flagged_for_review": flagged,
        "interpretation": (
            f"Gap of {max_gap:.1f} points between {max_pair[0]} and {max_pair[1]} exceeds the "
            f"{flag_threshold_pct_points}-point review threshold. This describes an outcome "
            f"difference, not its cause — investigate curriculum access, assessment design, "
            f"and sample composition before drawing conclusions."
            if flagged else
            f"Largest subgroup gap ({max_gap:.1f} points) is within the configured threshold."
        ),
    }


def run_fairness_analysis(
    df: pd.DataFrame,
    attributes: list[str],
    pass_threshold_pct: float,
    flag_threshold_pct_points: float,
    min_group_size: int,
) -> dict[str, Any]:
    return {
        attr: subgroup_analysis(df, attr, pass_threshold_pct, flag_threshold_pct_points, min_group_size)
        for attr in attributes
    }
