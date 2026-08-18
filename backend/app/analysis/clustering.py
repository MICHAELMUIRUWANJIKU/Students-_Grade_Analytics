"""
Clustering / segmentation: groups students by performance pattern across
subjects (e.g. "consistently strong", "STEM-leaning", "at risk across
the board") using KMeans on standardized per-subject mean scores.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from .correlation import _student_by_subject_matrix


def _pick_k_by_silhouette(scaled: np.ndarray, k_range: range, random_state: int) -> int:
    best_k, best_score = k_range.start, -1.0
    for k in k_range:
        if k >= scaled.shape[0]:
            continue
        labels = KMeans(n_clusters=k, random_state=random_state, n_init=10).fit_predict(scaled)
        if len(set(labels)) < 2:
            continue
        score = silhouette_score(scaled, labels)
        if score > best_score:
            best_k, best_score = k, score
    return best_k


def cluster_students(
    df: pd.DataFrame,
    n_clusters: int | str = 4,
    random_state: int = 42,
) -> dict[str, Any] | None:
    """
    n_clusters: an int, or "auto" to pick k in [2,6] via silhouette score.
    Students with missing scores in any subject are excluded from
    clustering (KMeans needs a complete matrix) — reported as n_excluded.
    """
    matrix = _student_by_subject_matrix(df)
    complete = matrix.dropna()
    n_excluded = matrix.shape[0] - complete.shape[0]

    if complete.shape[0] < 4 or complete.shape[1] < 2:
        return None  # not enough complete data to cluster meaningfully

    scaled = StandardScaler().fit_transform(complete.values)

    if n_clusters == "auto":
        k = _pick_k_by_silhouette(scaled, range(2, min(7, complete.shape[0])), random_state)
    else:
        k = min(int(n_clusters), complete.shape[0] - 1)

    model = KMeans(n_clusters=k, random_state=random_state, n_init=10)
    labels = model.fit_predict(scaled)

    complete = complete.copy()
    complete["cluster"] = labels

    # Describe each cluster by its per-subject mean profile, so a
    # non-technical reader can see WHY students landed together.
    cluster_profiles = []
    for c in sorted(set(labels)):
        members = complete[complete["cluster"] == c]
        profile = members[matrix.columns].mean().round(1).to_dict()
        cluster_profiles.append({
            "cluster": int(c),
            "n_students": int(len(members)),
            "mean_overall_pct": round(float(members[matrix.columns].mean(axis=1).mean()), 2),
            "subject_profile": profile,
            "student_ids": members.index.tolist(),
        })

    return {
        "k": k,
        "n_students_clustered": complete.shape[0],
        "n_students_excluded_incomplete_data": int(n_excluded),
        "clusters": cluster_profiles,
    }
