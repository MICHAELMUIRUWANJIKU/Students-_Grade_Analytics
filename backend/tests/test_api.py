"""
API tests using FastAPI's TestClient (httpx under the hood — no real
server/network needed). Uses the small fixture DataFrame written to a
temp CSV so tests don't depend on the large generated sample file.
"""
import io

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.store import store

client = TestClient(app)


@pytest.fixture(autouse=True)
def _clear_store():
    """Datasets are in-memory; reset between tests so they don't leak state."""
    yield
    for ds_id in list(store.list_ids()):
        store.delete(ds_id)


def _csv_bytes(raw_df) -> bytes:
    buf = io.StringIO()
    raw_df.to_csv(buf, index=False)
    return buf.getvalue().encode()


def test_health_check():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_upload_and_analyze_flow(raw_df):
    files = {"file": ("marks.csv", _csv_bytes(raw_df), "text/csv")}
    upload_resp = client.post("/api/datasets", files=files)
    assert upload_resp.status_code == 200
    dataset_id = upload_resp.json()["dataset_id"]
    assert upload_resp.json()["ingestion_report"]["n_rows_valid"] == 10

    analysis_resp = client.get(f"/api/datasets/{dataset_id}/analysis")
    assert analysis_resp.status_code == 200
    body = analysis_resp.json()
    assert body["dataset_id"] == dataset_id
    assert "descriptive" in body
    assert "recommendations" in body


def test_upload_rejects_bad_extension():
    files = {"file": ("marks.txt", b"not a csv", "text/plain")}
    resp = client.post("/api/datasets", files=files)
    assert resp.status_code == 400


def test_analysis_404_for_unknown_dataset():
    resp = client.get("/api/datasets/does-not-exist/analysis")
    assert resp.status_code == 404


def test_html_report_renders(raw_df):
    files = {"file": ("marks.csv", _csv_bytes(raw_df), "text/csv")}
    dataset_id = client.post("/api/datasets", files=files).json()["dataset_id"]
    resp = client.get(f"/api/datasets/{dataset_id}/report.html")
    assert resp.status_code == 200
    assert "Student Marks Analysis Report" in resp.text


def test_deidentified_export_drops_pii(raw_df):
    files = {"file": ("marks.csv", _csv_bytes(raw_df), "text/csv")}
    dataset_id = client.post("/api/datasets", files=files).json()["dataset_id"]
    resp = client.get(f"/api/datasets/{dataset_id}/export/deidentified.csv")
    assert resp.status_code == 200
    assert "student_name" not in resp.text
    assert "Alice" not in resp.text  # PII value should not leak even if column renamed


def test_delete_dataset(raw_df):
    files = {"file": ("marks.csv", _csv_bytes(raw_df), "text/csv")}
    dataset_id = client.post("/api/datasets", files=files).json()["dataset_id"]
    del_resp = client.delete(f"/api/datasets/{dataset_id}")
    assert del_resp.status_code == 200
    assert client.get(f"/api/datasets/{dataset_id}/analysis").status_code == 404
