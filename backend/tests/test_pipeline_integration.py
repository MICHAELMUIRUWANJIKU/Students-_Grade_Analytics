"""
Integration test: runs the full analysis pipeline against the generated
sample dataset (backend/sample_data/student_marks_sample.csv) and checks
every top-level report section is present and well-formed. This is the
"does the whole thing actually work together" test, complementing the
unit tests for individual modules.
"""
from pathlib import Path

import pytest

from app.analysis.ingestion import ingest
from app.analysis.pipeline import run_full_analysis

SAMPLE_CSV = Path(__file__).resolve().parents[1] / "sample_data" / "student_marks_sample.csv"


@pytest.mark.skipif(not SAMPLE_CSV.exists(), reason="run sample_data/generate_sample_data.py first")
def test_full_pipeline_runs_and_produces_all_sections(cfg):
    df, ingestion_report = ingest(SAMPLE_CSV, cfg["column_mapping"])
    assert ingestion_report.is_usable
    assert ingestion_report.n_rows_valid > 0

    report = run_full_analysis(df, cfg)

    expected_keys = {
        "descriptive", "performance", "trends", "comparative", "item_analysis",
        "correlation", "predictive_model", "clustering", "outliers", "fairness",
        "custom_aggregation", "recommendations",
    }
    assert expected_keys.issubset(report.keys())

    # Spot-check a few invariants rather than exact values (exact values
    # would make this test brittle to sample-data regeneration).
    assert report["descriptive"]["overall"]["n"] == len(df)
    assert 0 <= report["descriptive"]["overall"]["mean"] <= 100
    assert len(report["performance"]["top_bottom_performers"]["top"]) <= cfg["reporting"]["top_bottom_n"]
    assert isinstance(report["recommendations"], list) and len(report["recommendations"]) >= 1

    if report["clustering"]:
        total_clustered = sum(c["n_students"] for c in report["clustering"]["clusters"])
        assert total_clustered == report["clustering"]["n_students_clustered"]
