"""
Data ingestion: reads CSV/Excel, applies column_mapping from config.yaml,
validates required columns and types, and reports a missing-data summary.

DESIGN NOTE:
We deliberately do NOT silently drop or "fix" bad rows. We validate,
collect every problem into a structured report, and return it alongside
the (possibly still-imperfect) DataFrame. The caller (API layer) decides
whether to proceed, warn, or reject. Silent data cleaning is how you end
up with a report that confidently tells a teacher the wrong thing.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REQUIRED_CORE_COLUMNS = [
    "student_id",
    "class",
    "subject",
    "total_marks",
    "marks_obtained",
]

OPTIONAL_COLUMNS = [
    "student_name",
    "section",
    "gender",
    "socio_economic_status",
    "assessment_id",
    "assessment_name",
    "date",
    "item_id",
    "item_marks_obtained",
    "item_total_marks",
]


@dataclass
class IngestionReport:
    """Structured summary of data-quality issues found during ingestion."""
    n_rows_raw: int = 0
    n_rows_valid: int = 0
    missing_required_columns: list[str] = field(default_factory=list)
    missing_value_counts: dict[str, int] = field(default_factory=dict)
    invalid_rows: list[dict[str, Any]] = field(default_factory=list)  # row index + reason
    duplicate_row_count: int = 0
    has_item_level_data: bool = False

    @property
    def is_usable(self) -> bool:
        """False only if required columns are missing entirely — a hard stop."""
        return not self.missing_required_columns

    def to_dict(self) -> dict[str, Any]:
        return {
            "n_rows_raw": self.n_rows_raw,
            "n_rows_valid": self.n_rows_valid,
            "missing_required_columns": self.missing_required_columns,
            "missing_value_counts": self.missing_value_counts,
            "n_invalid_rows": len(self.invalid_rows),
            "invalid_rows_sample": self.invalid_rows[:20],
            "duplicate_row_count": self.duplicate_row_count,
            "has_item_level_data": self.has_item_level_data,
        }


def load_raw_file(path: str | Path) -> pd.DataFrame:
    """Load a CSV or Excel file into a DataFrame. Adjust here to add new formats."""
    path = Path(path)
    if path.suffix.lower() in (".csv",):
        return pd.read_csv(path)
    if path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(path)
    raise ValueError(f"Unsupported file type: {path.suffix}. Supported: .csv, .xlsx, .xls")


def apply_column_mapping(df: pd.DataFrame, column_mapping: dict[str, str]) -> pd.DataFrame:
    """
    Rename source columns -> internal names using config.yaml's column_mapping.
    Only renames columns that are actually present; missing ones are caught
    by `validate_and_clean` afterwards.
    """
    # invert: {internal_name: source_name} -> {source_name: internal_name}
    inverse = {source: internal for internal, source in column_mapping.items() if source in df.columns}
    return df.rename(columns=inverse)


def validate_and_clean(df: pd.DataFrame) -> tuple[pd.DataFrame, IngestionReport]:
    """
    Validates required columns/types, coerces numerics, flags invalid rows,
    and returns (clean_df, report). `clean_df` contains only structurally
    valid rows (numeric marks, marks_obtained <= total_marks, non-null id).
    """
    report = IngestionReport(n_rows_raw=len(df))

    missing_cols = [c for c in REQUIRED_CORE_COLUMNS if c not in df.columns]
    report.missing_required_columns = missing_cols
    if missing_cols:
        # Hard stop: can't safely proceed without these.
        return df, report

    df = df.copy()

    # Coerce numeric columns; non-numeric values become NaN (and get flagged).
    for col in ["total_marks", "marks_obtained"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # Missing-value summary across all columns present.
    report.missing_value_counts = {
        col: int(df[col].isna().sum()) for col in df.columns if df[col].isna().any()
    }

    # Row-level validity checks.
    invalid_mask = pd.Series(False, index=df.index)

    reasons = pd.Series([""] * len(df), index=df.index)

    def flag(mask: pd.Series, reason: str) -> None:
        nonlocal invalid_mask, reasons
        newly = mask & ~invalid_mask
        reasons.loc[newly] = reason
        invalid_mask = invalid_mask | mask

    flag(df["student_id"].isna(), "missing student_id")
    flag(df["total_marks"].isna() | df["marks_obtained"].isna(), "non-numeric or missing marks")
    flag(df["total_marks"] <= 0, "total_marks <= 0")
    # marks_obtained should not exceed total_marks (data-entry error) or be negative
    numeric_ok = df["total_marks"].notna() & df["marks_obtained"].notna()
    flag(numeric_ok & (df["marks_obtained"] > df["total_marks"]), "marks_obtained > total_marks")
    flag(numeric_ok & (df["marks_obtained"] < 0), "negative marks_obtained")

    report.invalid_rows = [
        {"row_index": int(i), "reason": reasons.loc[i]}
        for i in df.index[invalid_mask]
    ]

    # Duplicates: same student + subject + assessment_id (if present) counted twice.
    dedup_keys = [c for c in ["student_id", "subject", "assessment_id"] if c in df.columns]
    if dedup_keys:
        report.duplicate_row_count = int(df.duplicated(subset=dedup_keys, keep="first").sum())

    report.has_item_level_data = {"item_id", "item_marks_obtained", "item_total_marks"}.issubset(df.columns)

    clean_df = df.loc[~invalid_mask].reset_index(drop=True)
    report.n_rows_valid = len(clean_df)

    # Derived column used everywhere downstream: percentage score.
    clean_df["pct_score"] = (clean_df["marks_obtained"] / clean_df["total_marks"]) * 100.0

    return clean_df, report


def ingest(path: str | Path, column_mapping: dict[str, str]) -> tuple[pd.DataFrame, IngestionReport]:
    """Convenience wrapper: load -> map columns -> validate/clean."""
    raw = load_raw_file(path)
    mapped = apply_column_mapping(raw, column_mapping)
    return validate_and_clean(mapped)
