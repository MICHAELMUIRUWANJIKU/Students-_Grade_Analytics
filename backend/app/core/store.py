"""
Minimal in-memory dataset store, keyed by a generated dataset_id.

SCALING NOTE (see README "Scaling to production"):
This is fine for local, single-user use (matches the current requirement
of "run locally for now"). For multi-user / production deployment, swap
this for:
  - Postgres (persist the cleaned DataFrame as a table, or as Parquet in
    object storage + a metadata row in Postgres), and
  - Redis or a background job queue (Celery/RQ) if analysis runs get
    slow enough that they shouldn't block an HTTP request.
Because all analysis code in app/analysis/ takes a plain pandas
DataFrame + config dict and returns plain dicts, none of it needs to
change when you make this swap — only this file and the API layer's
persistence calls do.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

import pandas as pd

from ..analysis.ingestion import IngestionReport


@dataclass
class Dataset:
    dataset_id: str
    df: pd.DataFrame
    ingestion_report: IngestionReport
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    filename: str = ""


class DatasetStore:
    def __init__(self) -> None:
        self._datasets: dict[str, Dataset] = {}

    def add(self, df: pd.DataFrame, ingestion_report: IngestionReport, filename: str = "") -> Dataset:
        dataset_id = str(uuid.uuid4())
        ds = Dataset(dataset_id=dataset_id, df=df, ingestion_report=ingestion_report, filename=filename)
        self._datasets[dataset_id] = ds
        return ds

    def get(self, dataset_id: str) -> Dataset | None:
        return self._datasets.get(dataset_id)

    def delete(self, dataset_id: str) -> bool:
        return self._datasets.pop(dataset_id, None) is not None

    def list_ids(self) -> list[str]:
        return list(self._datasets.keys())


# Module-level singleton — simplest possible dependency for a
# single-process local app. See docstring above for the production swap.
store = DatasetStore()
