"""
Correlation and multivariate analysis: subject-vs-subject correlation
matrix (Pearson or Spearman), and PCA to see how much of the variance in
a student's subject scores is explained by a small number of underlying
factors (e.g. "general academic ability").
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


def _student_by_subject_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Pivots to one row per student, one column per subject, mean pct score."""
    return df.pivot_table(index="student_id", columns="subject", values="pct_score", aggfunc="mean")


def subject_correlation_matrix(df: pd.DataFrame, method: str = "pearson") -> dict[str, Any]:
    """
    method: 'pearson' (linear relationship) or 'spearman' (monotonic,
    robust to outliers/non-linearity — safer default with small classes).
    Requires students to have scores in multiple subjects to be informative.
    """
    matrix = _student_by_subject_matrix(df)
    if matrix.shape[1] < 2:
        return {"subjects": [], "matrix": []}
    corr = matrix.corr(method=method, min_periods=3)
    return {
        "subjects": corr.columns.tolist(),
        "matrix": [[None if pd.isna(v) else round(float(v), 3) for v in row] for row in corr.values],
        "method": method,
    }


def pca_analysis(df: pd.DataFrame, n_components: int = 3) -> dict[str, Any] | None:
    """
    PCA on the student x subject score matrix (rows with any missing
    subject dropped — PCA needs a complete matrix). Returns explained
    variance ratio per component and top-loading subjects, useful for
    answering "is there one general 'academic ability' factor, or do
    students split into distinct strength profiles (e.g. STEM vs
    humanities)?"
    """
    matrix = _student_by_subject_matrix(df).dropna()
    n_components = min(n_components, matrix.shape[1], matrix.shape[0])
    if matrix.shape[0] < 3 or matrix.shape[1] < 2 or n_components < 1:
        return None

    scaled = StandardScaler().fit_transform(matrix.values)
    pca = PCA(n_components=n_components, random_state=42)
    pca.fit(scaled)

    components = []
    for i, ratio in enumerate(pca.explained_variance_ratio_):
        loadings = dict(zip(matrix.columns, np.round(pca.components_[i], 3)))
        top_subjects = sorted(loadings.items(), key=lambda kv: -abs(kv[1]))[:3]
        components.append({
            "component": i + 1,
            "explained_variance_pct": round(float(ratio) * 100, 2),
            "top_loading_subjects": [{"subject": s, "loading": float(v)} for s, v in top_subjects],
        })
    return {
        "n_students_used": matrix.shape[0],
        "n_subjects_used": matrix.shape[1],
        "total_variance_explained_pct": round(float(pca.explained_variance_ratio_.sum()) * 100, 2),
        "components": components,
    }
