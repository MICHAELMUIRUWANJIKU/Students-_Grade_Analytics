from app.analysis import descriptive, performance


def test_overall_stats_shape(clean_df):
    stats = descriptive.overall_stats(clean_df)
    assert stats["n"] == len(clean_df)
    assert 0 <= stats["mean"] <= 100
    assert stats["min"] <= stats["median"] <= stats["max"]


def test_stats_by_group_has_both_subjects(clean_df):
    by_subject = descriptive.stats_by_group(clean_df, "subject")
    assert set(by_subject.keys()) == {"Math", "English"}


def test_missing_data_summary_reports_zero_after_cleaning(clean_df):
    # clean_df has already dropped rows with missing marks_obtained
    summary = descriptive.missing_data_summary(clean_df)
    assert summary["marks_obtained"]["n_missing"] == 0


def test_student_summary_one_row_per_student(clean_df):
    summary = performance.student_summary(clean_df)
    assert summary["student_id"].nunique() == len(summary)


def test_top_bottom_performers_ranks_correctly(clean_df):
    result = performance.top_bottom_performers(clean_df, n=2)
    top_means = [s["mean_pct"] for s in result["top"]]
    bottom_means = [s["mean_pct"] for s in result["bottom"]]
    assert top_means == sorted(top_means, reverse=True)
    assert min(top_means) >= max(bottom_means)
    # Alice (90, 95 -> 92.5 avg) should be a top performer; Bob (40, 35 -> 37.5) bottom
    assert "S1" in [s["student_id"] for s in result["top"]]
    assert "S2" in [s["student_id"] for s in result["bottom"]]


def test_pass_fail_rates_overall(clean_df):
    result = performance.pass_fail_rates(clean_df, pass_threshold_pct=50)
    assert 0 <= result["pass_rate_pct"] <= 100
    assert result["n"] == len(clean_df)
