"""
Custom aggregations: weighted scores (per assessment_weights in
config.yaml) and grade-letter assignment (per grade_boundaries).
"""
from __future__ import annotations

import pandas as pd


def assign_weight(assessment_name: str, weights_cfg: dict) -> float:
    """Case-insensitive substring match against weights_cfg['rules']; falls back to default_weight."""
    if not isinstance(assessment_name, str):
        return weights_cfg["default_weight"]
    name = assessment_name.lower()
    for rule in weights_cfg["rules"]:
        if rule["match"].lower() in name:
            return rule["weight"]
    return weights_cfg["default_weight"]


def add_weighted_score(df: pd.DataFrame, weights_cfg: dict) -> pd.DataFrame:
    df = df.copy()
    if "assessment_name" in df.columns:
        df["weight"] = df["assessment_name"].apply(lambda n: assign_weight(n, weights_cfg))
    else:
        df["weight"] = weights_cfg["default_weight"]
    return df


def weighted_subject_score(df: pd.DataFrame) -> pd.DataFrame:
    """
    Per student, per subject: weighted-average pct score using the
    'weight' column (added by add_weighted_score). This is what should
    feed a report card, as opposed to a naive unweighted mean.
    """
    def _wavg(sub: pd.DataFrame) -> float:
        total_weight = sub["weight"].sum()
        if total_weight == 0:
            return float(sub["pct_score"].mean())
        return float((sub["pct_score"] * sub["weight"]).sum() / total_weight)

    rows = []
    for (student_id, subject), sub in df.groupby(["student_id", "subject"]):
        rows.append({"student_id": student_id, "subject": subject,
                      "weighted_pct_score": round(_wavg(sub), 2), "n_assessments": len(sub)})
    return pd.DataFrame(rows)


def assign_grade(pct_score: float, grade_boundaries: list[dict]) -> str:
    """grade_boundaries is pre-sorted descending by min_pct (validated at config load)."""
    for band in grade_boundaries:
        if pct_score >= band["min_pct"]:
            return band["grade"]
    return grade_boundaries[-1]["grade"]


def add_grades(df: pd.DataFrame, grade_boundaries: list[dict], score_col: str = "pct_score") -> pd.DataFrame:
    df = df.copy()
    df["grade"] = df[score_col].apply(lambda p: assign_grade(p, grade_boundaries))
    return df
