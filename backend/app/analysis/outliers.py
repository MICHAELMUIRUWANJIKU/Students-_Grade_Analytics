"""
Outlier / anomaly detection on per-student mean scores, per subject.

Two interchangeable methods (pick via config.yaml -> outliers.method):
- 'iqr'    : Tukey fences — robust to non-normal distributions, the
             standard choice for small-to-medium classes. Recommended default.
- 'zscore' : flags |z| > threshold — simpler, but sensitive to the
             non-normality that's common with capped 0-100 percentage data.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def detect_outliers(
    df: pd.DataFrame,
    method: str = "iqr",
    iqr_multiplier: float = 1.5,
    zscore_threshold: float = 3.0,
) -> pd.DataFrame:
    """
    Returns a DataFrame of (student_id, subject, pct_score, direction,
    method) for every score flagged as an outlier relative to that
    subject's distribution. 'direction' is 'high' (unusually strong) or
    'low' (unusually weak / possible at-risk or data-entry-error case).
    """
    flagged = []
    for subject, sub in df.groupby("subject"):
        scores = sub["pct_score"]
        if method == "iqr":
            q1, q3 = scores.quantile(0.25), scores.quantile(0.75)
            iqr = q3 - q1
            lower, upper = q1 - iqr_multiplier * iqr, q3 + iqr_multiplier * iqr
        elif method == "zscore":
            mean, std = scores.mean(), scores.std(ddof=1)
            if std == 0 or np.isnan(std):
                continue
            lower, upper = mean - zscore_threshold * std, mean + zscore_threshold * std
        else:
            raise ValueError(f"Unknown outlier method: {method}")

        lows = sub[sub["pct_score"] < lower]
        highs = sub[sub["pct_score"] > upper]
        for _, row in lows.iterrows():
            flagged.append({"student_id": row["student_id"], "subject": subject,
                             "pct_score": round(float(row["pct_score"]), 2), "direction": "low", "method": method})
        for _, row in highs.iterrows():
            flagged.append({"student_id": row["student_id"], "subject": subject,
                             "pct_score": round(float(row["pct_score"]), 2), "direction": "high", "method": method})

    return pd.DataFrame(flagged)
