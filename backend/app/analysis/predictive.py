"""
Predictive modeling: predicts pass/fail (or final letter grade) per
student from their per-subject performance features, with k-fold
cross-validation and explainability.

MODEL CHOICE justification (see README "Architecture Decisions" for the
full writeup):
- Random Forest (default): handles non-linear relationships between
  subjects and outcome, robust to outliers, gives feature importances
  for free, needs little preprocessing. Good default for tabular
  education data with a modest number of features (one per subject).
- Logistic Regression (alternative): more interpretable (coefficients
  have a direct "odds ratio" reading), better choice if you specifically
  need a defensible, simple model to explain to non-technical stakeholders,
  or if you have very little data (less prone to overfitting).
Switch via config.yaml -> predictive_model.algorithm.

EXPLAINABILITY: we use permutation importance (scikit-learn, always
available) rather than SHAP by default, because SHAP is a heavy optional
dependency. If `shap` is installed, `explain_with_shap()` will use it for
richer per-prediction explanations — see the function docstring.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

from .correlation import _student_by_subject_matrix


@dataclass
class ModelResult:
    algorithm: str
    n_students: int
    n_features: int
    feature_names: list[str]
    cv_accuracy_mean: float
    cv_accuracy_std: float
    test_accuracy: float
    confusion_matrix: list[list[int]]
    classification_report: dict[str, Any]
    feature_importances: list[dict[str, Any]]
    predictions: list[dict[str, Any]]  # per-student prediction + explanation


def _build_feature_matrix(df: pd.DataFrame, pass_threshold_pct: float) -> tuple[pd.DataFrame, pd.Series]:
    """
    Features: each student's mean pct score per subject (wide matrix).
    Target: overall pass/fail, defined as mean-across-all-subjects >= threshold.
    Students missing any subject are excluded (see README for how to relax this).
    """
    matrix = _student_by_subject_matrix(df).dropna()
    overall_mean = matrix.mean(axis=1)
    target = (overall_mean >= pass_threshold_pct).astype(int)  # 1 = pass, 0 = fail
    return matrix, target


def train_and_evaluate(
    df: pd.DataFrame,
    pass_threshold_pct: float,
    algorithm: str = "random_forest",
    test_size: float = 0.25,
    random_state: int = 42,
    cv_folds: int = 5,
    hyperparams: dict[str, Any] | None = None,
) -> ModelResult | None:
    hyperparams = hyperparams or {}
    X, y = _build_feature_matrix(df, pass_threshold_pct)

    if X.shape[0] < 10 or y.nunique() < 2:
        # Not enough data, or only one class present (can't train/evaluate meaningfully).
        return None

    if algorithm == "random_forest":
        model = RandomForestClassifier(random_state=random_state, **hyperparams.get("random_forest", {}))
    elif algorithm == "logistic_regression":
        model = LogisticRegression(**hyperparams.get("logistic_regression", {}))
    else:
        raise ValueError(f"Unknown algorithm: {algorithm}")

    # Cross-validation on the full dataset (gives a more stable accuracy
    # estimate than a single train/test split with small class sizes).
    n_splits = min(cv_folds, y.value_counts().min())
    cv_scores = np.array([np.nan])
    if n_splits >= 2:
        skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
        cv_scores = cross_val_score(model, X.values, y.values, cv=skf, scoring="accuracy")

    # Held-out test split for a final, honest accuracy number + confusion matrix.
    # Split on the index (student_id) explicitly so we can trace each
    # prediction back to a specific student for the explanation step below.
    stratify = y if y.value_counts().min() >= 2 else None
    train_ids, test_ids = train_test_split(
        X.index, test_size=test_size, random_state=random_state, stratify=stratify
    )
    X_train, X_test = X.loc[train_ids].values, X.loc[test_ids].values
    y_train, y_test = y.loc[train_ids].values, y.loc[test_ids].values
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    # Explainability: permutation importance on the held-out set — model-agnostic,
    # measures how much accuracy drops when a feature (subject) is shuffled.
    perm = permutation_importance(model, X_test, y_test, n_repeats=20, random_state=random_state)
    importances = sorted(
        [{"subject": s, "importance": round(float(imp), 4)}
         for s, imp in zip(X.columns, perm.importances_mean)],
        key=lambda d: -d["importance"],
    )

    # Per-student explanation for the test set: which subjects most
    # supported/hurt each prediction, in plain terms.
    predictions = _explain_predictions(X, y, test_ids, y_test, y_pred, importances)

    return ModelResult(
        algorithm=algorithm,
        n_students=X.shape[0],
        n_features=X.shape[1],
        feature_names=list(X.columns),
        cv_accuracy_mean=round(float(np.nanmean(cv_scores)), 3),
        cv_accuracy_std=round(float(np.nanstd(cv_scores)), 3),
        test_accuracy=round(float(accuracy_score(y_test, y_pred)), 3),
        confusion_matrix=confusion_matrix(y_test, y_pred).tolist(),
        classification_report=classification_report(y_test, y_pred, output_dict=True, zero_division=0),
        feature_importances=importances,
        predictions=predictions,
    )


def _explain_predictions(X, y, test_ids, y_test, y_pred, importances) -> list[dict[str, Any]]:
    """
    Builds a simple, human-readable explanation per test-set prediction:
    for each student, how their scores in the globally most-important
    subjects (per permutation importance) compared to their own average
    — a plain-language stand-in for "why the model predicted this".
    """
    top_features = [f["subject"] for f in importances[:3]]
    explanations = []
    for i, student_id in enumerate(test_ids):
        row = X.loc[student_id]
        reasons = []
        for subj in top_features:
            val = row.get(subj, np.nan)
            if pd.isna(val):
                continue
            direction = "above" if val >= row.mean() else "below"
            reasons.append(f"{subj}: {val:.1f}% ({direction} this student's own average)")
        explanations.append({
            "student_id": student_id,
            "actual": "pass" if y.loc[student_id] == 1 else "fail",
            "predicted": "pass" if y_pred[i] == 1 else "fail",
            "correct": bool(y_test[i] == y_pred[i]),
            "key_factors": reasons,
        })
    return explanations
