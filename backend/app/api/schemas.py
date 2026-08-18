"""
Pydantic response models. Kept intentionally loose (dict[str, Any] for
most nested analysis payloads) rather than fully typing every nested
analysis structure — the analysis report shape is rich and evolves as
you add analyses; over-typing it here would mean updating two places
every time you add a metric. Top-level structure IS typed so API
consumers get a stable contract for navigation.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class IngestionReportModel(BaseModel):
    n_rows_raw: int
    n_rows_valid: int
    missing_required_columns: list[str]
    missing_value_counts: dict[str, int]
    n_invalid_rows: int
    invalid_rows_sample: list[dict[str, Any]]
    duplicate_row_count: int
    has_item_level_data: bool


class UploadResponse(BaseModel):
    dataset_id: str
    ingestion_report: IngestionReportModel
    message: str


class AnalysisReportResponse(BaseModel):
    dataset_id: str
    descriptive: dict[str, Any]
    performance: dict[str, Any]
    trends: dict[str, Any]
    comparative: dict[str, Any]
    item_analysis: dict[str, Any] | None
    correlation: dict[str, Any]
    predictive_model: dict[str, Any] | None
    clustering: dict[str, Any] | None
    outliers: list[dict[str, Any]]
    fairness: dict[str, Any] | None
    custom_aggregation: dict[str, Any]
    recommendations: list[dict[str, str]]


class ErrorResponse(BaseModel):
    detail: str
