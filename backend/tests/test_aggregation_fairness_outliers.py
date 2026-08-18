import pandas as pd

from app.analysis import aggregation, fairness, outliers


def test_assign_grade_boundaries(cfg):
    boundaries = cfg["grade_boundaries"]
    assert aggregation.assign_grade(95, boundaries) == "A+"
    assert aggregation.assign_grade(85, boundaries) == "A"
    assert aggregation.assign_grade(49, boundaries) == "F"
    assert aggregation.assign_grade(50, boundaries) == "D"


def test_assign_weight_matches_rules(cfg):
    weights = cfg["assessment_weights"]
    assert aggregation.assign_weight("Final Exam", weights) == 2.0
    assert aggregation.assign_weight("Midterm 1", weights) == 1.5
    assert aggregation.assign_weight("Pop Quiz", weights) == 0.5
    assert aggregation.assign_weight("Random Task", weights) == weights["default_weight"]


def test_weighted_subject_score_uses_weights(clean_df, cfg):
    df = aggregation.add_weighted_score(clean_df, cfg["assessment_weights"])
    weighted = aggregation.weighted_subject_score(df)
    # Every student+subject pair present in clean_df should appear
    assert len(weighted) == df.groupby(["student_id", "subject"]).ngroups


def test_fairness_flags_large_gap():
    # Deliberately unbalanced synthetic data: group A much higher than group B
    df = pd.DataFrame({
        "student_id": [f"S{i}" for i in range(20)],
        "subject": ["Math"] * 20,
        "pct_score": [90] * 10 + [40] * 10,
        "gender": ["F"] * 10 + ["M"] * 10,
    })
    result = fairness.subgroup_analysis(
        df, "gender", pass_threshold_pct=50, flag_threshold_pct_points=8.0, min_group_size=3
    )
    assert result["flagged_for_review"] is True
    assert result["largest_gap_pct_points"] > 40


def test_fairness_respects_min_group_size():
    df = pd.DataFrame({
        "student_id": ["S1", "S2", "S3"],
        "subject": ["Math"] * 3,
        "pct_score": [80, 85, 90],
        "gender": ["F", "F", "M"],  # M group has only 1 student
    })
    result = fairness.subgroup_analysis(
        df, "gender", pass_threshold_pct=50, flag_threshold_pct_points=8.0, min_group_size=2
    )
    assert "M" not in result["groups"]  # excluded: below min_group_size


def test_outlier_detection_iqr_flags_extreme_low_score():
    df = pd.DataFrame({
        "student_id": [f"S{i}" for i in range(10)],
        "subject": ["Math"] * 10,
        "pct_score": [70, 72, 75, 71, 73, 74, 76, 72, 71, 5],  # last one is a clear outlier
    })
    result = outliers.detect_outliers(df, method="iqr", iqr_multiplier=1.5)
    assert len(result) >= 1
    assert result.iloc[0]["direction"] == "low"
