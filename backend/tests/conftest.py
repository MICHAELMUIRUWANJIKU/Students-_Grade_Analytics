"""Shared pytest fixtures: a small, hand-crafted DataFrame (fast, deterministic)
plus the real config, so tests don't depend on the large generated sample CSV."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import load_config  # noqa: E402


@pytest.fixture(scope="session")
def cfg():
    return load_config(Path(__file__).resolve().parents[1] / "config.yaml")


@pytest.fixture
def raw_df() -> pd.DataFrame:
    """
    A small, deliberately imperfect dataset: 6 students x 2 subjects x 2
    assessments, with one missing mark and one invalid (marks > total)
    row, so ingestion tests have something to catch.
    """
    rows = [
        # student_id, name, class, section, gender, ses, assessment_id, assessment_name, date, subject, total, obtained
        ("S1", "Alice", "9", "A", "F", "Low", "A1", "Quiz 1", "2025-01-10", "Math", 100, 90),
        ("S1", "Alice", "9", "A", "F", "Low", "A2", "Quiz 2", "2025-02-10", "Math", 100, 95),
        ("S2", "Bob", "9", "A", "M", "High", "A1", "Quiz 1", "2025-01-10", "Math", 100, 40),
        ("S2", "Bob", "9", "A", "M", "High", "A2", "Quiz 2", "2025-02-10", "Math", 100, 35),
        ("S3", "Cara", "9", "B", "F", "Medium", "A1", "Quiz 1", "2025-01-10", "Math", 100, 70),
        ("S3", "Cara", "9", "B", "F", "Medium", "A2", "Quiz 2", "2025-02-10", "Math", 100, 72),
        ("S4", "Dan", "9", "B", "M", "Medium", "A1", "Quiz 1", "2025-01-10", "English", 100, 60),
        ("S4", "Dan", "9", "B", "M", "Medium", "A2", "Quiz 2", "2025-02-10", "English", 100, None),  # missing mark
        ("S5", "Eve", "9", "A", "F", "High", "A1", "Quiz 1", "2025-01-10", "English", 100, 150),  # invalid: > total
        ("S5", "Eve", "9", "A", "F", "High", "A2", "Quiz 2", "2025-02-10", "English", 100, 88),
        ("S6", "Fay", "9", "B", "F", "Low", "A1", "Quiz 1", "2025-01-10", "English", 100, 55),
        ("S6", "Fay", "9", "B", "F", "Low", "A2", "Quiz 2", "2025-02-10", "English", 100, 58),
    ]
    cols = ["student_id", "student_name", "class", "section", "gender", "socio_economic_status",
            "assessment_id", "assessment_name", "date", "subject", "total_marks", "marks_obtained"]
    return pd.DataFrame(rows, columns=cols)


@pytest.fixture
def clean_df(raw_df, cfg):
    from app.analysis.ingestion import validate_and_clean
    df, _ = validate_and_clean(raw_df)
    return df
