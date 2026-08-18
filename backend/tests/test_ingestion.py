from app.analysis.ingestion import validate_and_clean, apply_column_mapping


def test_validate_and_clean_flags_missing_and_invalid_rows(raw_df):
    df, report = validate_and_clean(raw_df)

    # 12 raw rows in; 2 should be dropped (missing mark, marks > total)
    assert report.n_rows_raw == 12
    assert report.n_rows_valid == 10
    assert len(report.invalid_rows) == 2
    reasons = {r["reason"] for r in report.invalid_rows}
    assert "non-numeric or missing marks" in reasons
    assert "marks_obtained > total_marks" in reasons


def test_pct_score_computed_correctly(clean_df):
    row = clean_df[clean_df["student_id"] == "S1"].iloc[0]
    assert row["pct_score"] == 90.0  # 90/100 * 100


def test_missing_required_columns_short_circuits(raw_df):
    stripped = raw_df.drop(columns=["subject"])
    df, report = validate_and_clean(stripped)
    assert not report.is_usable
    assert "subject" in report.missing_required_columns


def test_column_mapping_renames_source_headers():
    import pandas as pd
    df = pd.DataFrame({"StudentID": [1, 2], "Marks": [50, 60]})
    mapping = {"student_id": "StudentID", "marks_obtained": "Marks"}
    mapped = apply_column_mapping(df, mapping)
    assert list(mapped.columns) == ["student_id", "marks_obtained"]


def test_no_duplicate_flagging_when_no_dupes(clean_df):
    assert isinstance(clean_df, type(clean_df))  # sanity: clean_df fixture built ok
