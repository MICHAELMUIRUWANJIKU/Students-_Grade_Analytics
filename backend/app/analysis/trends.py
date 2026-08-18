"""
Trend analysis: term-over-term / assessment-over-assessment progression,
per student and for the cohort as a whole.

Approach: we don't assume evenly-spaced terms. We order each student's
assessments by date (falling back to assessment order in the file if no
date column exists) and fit a simple linear regression (slope = pct
points change per assessment) — good enough to classify "improving /
declining / stable" without overfitting to a handful of data points.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _order_column(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if "date" in df.columns and df["date"].notna().any():
        df["_order"] = df["date"]
    else:
        # No usable date: fall back to row order within each student+subject,
        # which assumes the input file is chronologically sorted.
        df["_order"] = df.groupby(["student_id", "subject"]).cumcount()
    return df


def student_trends(df: pd.DataFrame, min_points: int = 2) -> pd.DataFrame:
    """
    Per student, per subject: linear trend slope (pct points / assessment)
    and a qualitative label. Students/subjects with fewer than `min_points`
    data points are skipped (a trend from 1 point is meaningless).
    """
    df = _order_column(df)
    rows = []
    for (student_id, subject), sub in df.groupby(["student_id", "subject"]):
        sub = sub.sort_values("_order")
        if len(sub) < min_points:
            continue
        x = np.arange(len(sub))
        y = sub["pct_score"].values
        slope, intercept = np.polyfit(x, y, 1)
        label = "improving" if slope > 1.0 else "declining" if slope < -1.0 else "stable"
        rows.append({
            "student_id": student_id,
            "subject": subject,
            "n_points": len(sub),
            "slope_pct_per_assessment": round(float(slope), 2),
            "first_score": round(float(y[0]), 2),
            "last_score": round(float(y[-1]), 2),
            "trend": label,
        })
    return pd.DataFrame(rows)


def cohort_trend(df: pd.DataFrame) -> list[dict[str, Any]]:
    """
    Cohort-level progression: mean pct score per assessment_name/date,
    in chronological order — the "is the whole class improving" view.
    """
    df = _order_column(df)
    group_col = "assessment_name" if "assessment_name" in df.columns else "assessment_id"
    if group_col not in df.columns:
        return []
    grouped = (
        df.groupby(group_col)
        .agg(mean_pct=("pct_score", "mean"), n=("pct_score", "size"), order=("_order", "min"))
        .reset_index()
        .sort_values("order")
    )
    grouped["mean_pct"] = grouped["mean_pct"].round(2)
    return grouped[[group_col, "mean_pct", "n"]].to_dict(orient="records")
