"""
API routes.

Endpoints:
  POST   /api/datasets                 upload a CSV/Excel file -> dataset_id + ingestion report
  GET    /api/datasets                 list uploaded dataset ids
  GET    /api/datasets/{id}/analysis   run (and cache) the full analysis report
  GET    /api/datasets/{id}/report.html  human-readable HTML report (for printing/sharing)
  GET    /api/datasets/{id}/export/deidentified.csv  privacy-safe export
  DELETE /api/datasets/{id}            remove a dataset from memory
"""
from __future__ import annotations

import hashlib
import io
import tempfile
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse

from ..analysis.ingestion import ingest
from ..analysis.pipeline import run_full_analysis
from ..core.config import load_config
from ..core.store import store
from ..reporting.html_report import render_html_report
from .schemas import AnalysisReportResponse, UploadResponse

router = APIRouter(prefix="/api")

# Simple cache so repeated GETs of the same dataset's analysis don't
# re-run the full pipeline (predictive modeling especially) every time.
_analysis_cache: dict[str, dict] = {}


@router.post("/datasets", response_model=UploadResponse)
async def upload_dataset(file: UploadFile = File(...)) -> UploadResponse:
    if not file.filename or not file.filename.lower().endswith((".csv", ".xlsx", ".xls")):
        raise HTTPException(400, "Only .csv, .xlsx, .xls files are supported.")

    cfg = load_config()
    suffix = Path(file.filename).suffix
    contents = await file.read()

    # Write to a temp file so we can reuse the same load_raw_file() path
    # regardless of upload transport (keeps ingestion.py transport-agnostic).
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        df, ingestion_report = ingest(tmp_path, cfg["column_mapping"])
    except Exception as exc:  # noqa: BLE001 — surface as a clean 400, not a 500 stack trace
        raise HTTPException(400, f"Failed to parse file: {exc}") from exc
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    if not ingestion_report.is_usable:
        raise HTTPException(
            422,
            f"File is missing required column(s): {ingestion_report.missing_required_columns}. "
            f"Check config.yaml's column_mapping if your file uses different header names.",
        )

    dataset = store.add(df, ingestion_report, filename=file.filename)
    return UploadResponse(
        dataset_id=dataset.dataset_id,
        ingestion_report=ingestion_report.to_dict(),
        message=f"Ingested {ingestion_report.n_rows_valid}/{ingestion_report.n_rows_raw} rows successfully.",
    )


@router.get("/datasets")
async def list_datasets() -> dict:
    return {"dataset_ids": store.list_ids()}


@router.get("/datasets/{dataset_id}/analysis", response_model=AnalysisReportResponse)
async def get_analysis(dataset_id: str) -> AnalysisReportResponse:
    dataset = store.get(dataset_id)
    if dataset is None:
        raise HTTPException(404, "Dataset not found. Upload it again — datasets are in-memory and reset on restart.")

    if dataset_id not in _analysis_cache:
        cfg = load_config()
        _analysis_cache[dataset_id] = run_full_analysis(dataset.df, cfg)

    report = _analysis_cache[dataset_id]
    return AnalysisReportResponse(dataset_id=dataset_id, **report)


@router.get("/datasets/{dataset_id}/report.html", response_class=HTMLResponse)
async def get_html_report(dataset_id: str) -> HTMLResponse:
    dataset = store.get(dataset_id)
    if dataset is None:
        raise HTTPException(404, "Dataset not found.")
    if dataset_id not in _analysis_cache:
        cfg = load_config()
        _analysis_cache[dataset_id] = run_full_analysis(dataset.df, cfg)
    html = render_html_report(_analysis_cache[dataset_id], filename=dataset.filename)
    return HTMLResponse(content=html)


@router.get("/datasets/{dataset_id}/export/deidentified.csv")
async def export_deidentified(dataset_id: str) -> StreamingResponse:
    """
    Privacy-safe export: drops PII columns (config.yaml -> privacy.pii_columns)
    and salts+hashes student_id if privacy.pseudonymize_id is true.
    """
    dataset = store.get(dataset_id)
    if dataset is None:
        raise HTTPException(404, "Dataset not found.")

    cfg = load_config()
    df = dataset.df.copy()
    for col in cfg["privacy"]["pii_columns"]:
        if col in df.columns:
            df = df.drop(columns=[col])

    if cfg["privacy"]["pseudonymize_id"] and "student_id" in df.columns:
        salt = dataset_id  # per-dataset salt: same student gets a stable pseudonym within one export, not across datasets
        df["student_id"] = df["student_id"].astype(str).apply(
            lambda sid: hashlib.sha256(f"{salt}{sid}".encode()).hexdigest()[:12]
        )

    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=deidentified_export.csv"},
    )


@router.delete("/datasets/{dataset_id}")
async def delete_dataset(dataset_id: str) -> dict:
    _analysis_cache.pop(dataset_id, None)
    if not store.delete(dataset_id):
        raise HTTPException(404, "Dataset not found.")
    return {"deleted": dataset_id}
