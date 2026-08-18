"""
Item/assessment (question-level) analysis. ONLY runs if the input data
includes item_id / item_marks_obtained / item_total_marks columns — this
is optional per-question data, not every school will have it.

- Difficulty index (p-value): mean proportion-correct on an item. Low = hard.
- Discrimination index: correlation between item score and total test
  score, excluding that item (point-biserial-style). High = the item
  usefully separates strong from weak students.
- Cronbach's alpha: internal-consistency reliability of a multi-item
  assessment (how consistently items measure the same underlying skill).
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _item_matrix(df: pd.DataFrame, assessment_id: str) -> pd.DataFrame:
    """
    Pivots long-format item rows into a (student x item) proportion-correct
    matrix for one assessment.
    """
    sub = df[df["assessment_id"] == assessment_id].copy()
    sub["item_pct"] = sub["item_marks_obtained"] / sub["item_total_marks"]
    matrix = sub.pivot_table(index="student_id", columns="item_id", values="item_pct")
    return matrix


def item_difficulty_and_discrimination(df: pd.DataFrame, assessment_id: str) -> pd.DataFrame:
    matrix = _item_matrix(df, assessment_id)
    if matrix.shape[1] == 0 or matrix.shape[0] < 3:
        return pd.DataFrame()

    total_score = matrix.sum(axis=1)
    rows = []
    for item in matrix.columns:
        item_scores = matrix[item]
        difficulty = float(item_scores.mean(skipna=True))
        rest_total = total_score - item_scores.fillna(0)
        valid = item_scores.notna()
        if valid.sum() > 2 and item_scores[valid].std(ddof=1) > 0 and rest_total[valid].std(ddof=1) > 0:
            discrimination = float(np.corrcoef(item_scores[valid], rest_total[valid])[0, 1])
        else:
            discrimination = np.nan
        rows.append({
            "item_id": item,
            "difficulty_index": round(difficulty, 3),
            "discrimination_index": round(discrimination, 3) if not np.isnan(discrimination) else None,
            "n_responses": int(valid.sum()),
            "flag": _flag_item(difficulty, discrimination),
        })
    return pd.DataFrame(rows)


def _flag_item(difficulty: float, discrimination: float) -> str | None:
    if difficulty < 0.2:
        return "very hard (low pass rate) — review for clarity/curriculum alignment"
    if difficulty > 0.95:
        return "very easy — limited value for distinguishing performance"
    if not np.isnan(discrimination) and discrimination < 0.1:
        return "poor discrimination — strong and weak students score similarly on this item"
    return None


def cronbachs_alpha(df: pd.DataFrame, assessment_id: str) -> dict[str, Any] | None:
    """
    Cronbach's alpha for a multi-item assessment.
    alpha = (k / (k-1)) * (1 - sum(item_variances) / total_variance)
    Rule of thumb: >0.9 excellent, 0.8-0.9 good, 0.7-0.8 acceptable, <0.7 questionable.
    """
    matrix = _item_matrix(df, assessment_id).dropna()
    k = matrix.shape[1]
    if k < 2 or matrix.shape[0] < 3:
        return None
    item_variances = matrix.var(ddof=1, axis=0).sum()
    total_variance = matrix.sum(axis=1).var(ddof=1)
    if total_variance == 0:
        return None
    alpha = (k / (k - 1)) * (1 - item_variances / total_variance)
    interpretation = (
        "excellent" if alpha >= 0.9 else
        "good" if alpha >= 0.8 else
        "acceptable" if alpha >= 0.7 else
        "questionable — items may not be measuring a consistent construct"
    )
    return {"assessment_id": assessment_id, "n_items": k, "n_students": matrix.shape[0],
            "cronbachs_alpha": round(float(alpha), 3), "interpretation": interpretation}
