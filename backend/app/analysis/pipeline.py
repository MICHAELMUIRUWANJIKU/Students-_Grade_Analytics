"""
Pipeline orchestrator: runs every analysis module against ingested data
and assembles one JSON-serializable report dict. This is what both the
FastAPI endpoints and the CLI report exporter call.

WHY one big orchestrator function instead of the API layer calling each
module directly?
Keeps the "what analyses run, in what order, with what config" logic in
one place, independent of whether it's triggered via HTTP, CLI, or a
scheduled job — the API layer and CLI both just call `run_full_analysis`.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from . import (
    aggregation,
    clustering,
    comparative,
    correlation,
    descriptive,
    fairness,
    item_analysis,
    outliers,
    performance,
    predictive,
    trends,
)


def run_full_analysis(df: pd.DataFrame, cfg: dict[str, Any]) -> dict[str, Any]:
    """
    df: cleaned DataFrame from ingestion.validate_and_clean (has pct_score column).
    cfg: the parsed config.yaml dict.
    Returns a nested dict covering every analysis class in the spec.
    Any module that can't run on this data (e.g. no item-level columns)
    returns None/empty rather than raising, and is labeled accordingly.
    """
    report: dict[str, Any] = {}

    # 1. Descriptive statistics
    report["descriptive"] = {
        "overall": descriptive.overall_stats(df),
        "by_subject": descriptive.stats_by_group(df, "subject"),
        "by_class": descriptive.stats_by_group(df, "class"),
        "missing_data": descriptive.missing_data_summary(df),
        "histogram": descriptive.histogram_bins(df),
    }

    # 2. Subject-wise / student-wise performance
    report["performance"] = {
        "subject_summary": performance.subject_summary(df).to_dict(orient="records"),
        "top_bottom_performers": performance.top_bottom_performers(df, n=cfg["reporting"]["top_bottom_n"]),
        "pass_fail_overall": performance.pass_fail_rates(df, cfg["pass_threshold_pct"]),
        "pass_fail_by_subject": performance.pass_fail_rates(df, cfg["pass_threshold_pct"], "subject"),
    }

    # 3. Trend analysis
    report["trends"] = {
        "student_trends_sample": trends.student_trends(
            df, min_points=cfg["reporting"]["min_assessments_for_trend"]
        ).head(50).to_dict(orient="records"),
        "cohort_trend": trends.cohort_trend(df),
    }

    # 4. Comparative analysis
    df_z = comparative.add_zscores(df)
    df_norm = comparative.normalized_scores(df_z)
    report["comparative"] = {
        "by_class": comparative.group_comparison(df, "class").to_dict(orient="records"),
        "by_section": (
            comparative.group_comparison(df, "section").to_dict(orient="records")
            if "section" in df.columns else []
        ),
        "sample_zscores_and_normalized": df_norm[
            [c for c in ["student_id", "subject", "pct_score", "z_score", "normalized_score"] if c in df_norm.columns]
        ].head(50).to_dict(orient="records"),
    }

    # 5. Item/assessment analysis (only if item-level columns exist)
    if {"item_id", "item_marks_obtained", "item_total_marks"}.issubset(df.columns):
        item_reports = {}
        for aid in df.loc[df["item_id"].notna(), "assessment_id"].unique():
            diff_disc = item_analysis.item_difficulty_and_discrimination(df, aid)
            alpha = item_analysis.cronbachs_alpha(df, aid)
            if not diff_disc.empty:
                item_reports[aid] = {
                    "items": diff_disc.to_dict(orient="records"),
                    "cronbachs_alpha": alpha,
                }
        report["item_analysis"] = item_reports if item_reports else None
    else:
        report["item_analysis"] = None

    # 6. Correlation & multivariate analysis
    report["correlation"] = {
        "subject_correlation": correlation.subject_correlation_matrix(
            df, method=cfg["reporting"]["correlation_method"]
        ),
        "pca": correlation.pca_analysis(df),
    }

    # 7. Predictive modeling
    if cfg["predictive_model"]["enabled"]:
        model_result = predictive.train_and_evaluate(
            df,
            pass_threshold_pct=cfg["pass_threshold_pct"],
            algorithm=cfg["predictive_model"]["algorithm"],
            test_size=cfg["predictive_model"]["test_size"],
            random_state=cfg["predictive_model"]["random_state"],
            cv_folds=cfg["predictive_model"]["cross_validation_folds"],
            hyperparams=cfg["predictive_model"]["hyperparameters"],
        )
        report["predictive_model"] = _model_result_to_dict(model_result)
    else:
        report["predictive_model"] = None

    # 8. Clustering / segmentation
    report["clustering"] = clustering.cluster_students(
        df,
        n_clusters=cfg["clustering"]["n_clusters"],
        random_state=cfg["clustering"]["random_state"],
    )

    # 9. Outlier detection
    report["outliers"] = outliers.detect_outliers(
        df,
        method=cfg["outliers"]["method"],
        iqr_multiplier=cfg["outliers"]["iqr_multiplier"],
        zscore_threshold=cfg["outliers"]["zscore_threshold"],
    ).to_dict(orient="records")

    # 10. Equity / fairness
    if cfg["fairness"]["enabled"]:
        report["fairness"] = fairness.run_fairness_analysis(
            df,
            attributes=cfg["fairness"]["attributes"],
            pass_threshold_pct=cfg["pass_threshold_pct"],
            flag_threshold_pct_points=cfg["fairness"]["flag_threshold_pct_points"],
            min_group_size=cfg["fairness"]["min_group_size"],
        )
    else:
        report["fairness"] = None

    # 11. Custom aggregations (weighted scores, grades)
    df_weighted = aggregation.add_weighted_score(df, cfg["assessment_weights"])
    weighted_scores = aggregation.weighted_subject_score(df_weighted)
    weighted_scores = aggregation.add_grades(weighted_scores, cfg["grade_boundaries"], "weighted_pct_score")
    report["custom_aggregation"] = {
        "weighted_subject_scores_sample": weighted_scores.head(50).to_dict(orient="records"),
        "grade_distribution": weighted_scores["grade"].value_counts().to_dict(),
    }

    # 12. Recommendations (derived from the above — see recommendations.py)
    from .recommendations import generate_recommendations  # local import avoids circular import at module load
    report["recommendations"] = generate_recommendations(df, report, cfg)

    return report


def _model_result_to_dict(result) -> dict[str, Any] | None:
    if result is None:
        return {"status": "skipped", "reason": "insufficient data (need >=10 students with complete subject scores and both pass/fail classes present)"}
    return {
        "status": "ok",
        "algorithm": result.algorithm,
        "n_students": result.n_students,
        "n_features": result.n_features,
        "feature_names": result.feature_names,
        "cv_accuracy_mean": result.cv_accuracy_mean,
        "cv_accuracy_std": result.cv_accuracy_std,
        "test_accuracy": result.test_accuracy,
        "confusion_matrix": result.confusion_matrix,
        "classification_report": result.classification_report,
        "feature_importances": result.feature_importances,
        "sample_predictions_with_explanations": result.predictions[:15],
    }
