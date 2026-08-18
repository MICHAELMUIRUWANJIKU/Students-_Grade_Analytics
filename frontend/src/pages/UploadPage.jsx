import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { uploadDataset, getAnalysis } from "../api/client.js";

export default function UploadPage({ onLoaded }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [ingestionReport, setIngestionReport] = useState(null);
  const inputRef = useRef(null);
  const navigate = useNavigate();

  async function handleFile(file) {
    if (!file) return;
    setBusy(true);
    setError(null);
    setIngestionReport(null);
    try {
      const uploadResult = await uploadDataset(file);
      setIngestionReport(uploadResult.ingestion_report);
      const report = await getAnalysis(uploadResult.dataset_id);
      onLoaded(uploadResult.dataset_id, report, file.name);
      navigate("/overview");
    } catch (err) {
      // Surface the backend's error detail if present, else a generic message.
      setError(err?.response?.data?.detail || "Upload failed. Check the file format and try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h2>Upload student marks</h2>
      <p className="muted">
        CSV or Excel file. Required columns: student_id, class, subject, total_marks, marks_obtained.
        Optional: student_name, section, gender, socio_economic_status, assessment_id, assessment_name,
        date, item_id, item_marks_obtained, item_total_marks (for question-level analysis).
      </p>

      {error && <div className="error-banner">{error}</div>}

      <div
        className="dropzone"
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          handleFile(e.dataTransfer.files?.[0]);
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.xlsx,.xls"
          style={{ display: "none" }}
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
        {busy ? (
          <p>Analyzing… this can take a few seconds for larger files.</p>
        ) : (
          <>
            <p style={{ fontSize: 32, margin: 0 }}>📁</p>
            <p>
              <strong>Click to choose a file</strong> or drag one here
            </p>
          </>
        )}
      </div>

      {ingestionReport && (
        <div className="card" style={{ marginTop: 20 }}>
          <h3 style={{ marginTop: 0 }}>Data quality summary</h3>
          <p>
            {ingestionReport.n_rows_valid} of {ingestionReport.n_rows_raw} rows were valid and used in the
            analysis. {ingestionReport.n_invalid_rows} row(s) were excluded (missing/invalid marks).
          </p>
          {ingestionReport.duplicate_row_count > 0 && (
            <p className="muted">⚠ {ingestionReport.duplicate_row_count} possible duplicate row(s) detected.</p>
          )}
        </div>
      )}

      <div className="card" style={{ marginTop: 20 }}>
        <h3 style={{ marginTop: 0 }}>Don't have a file handy?</h3>
        <p className="muted">
          Generate the bundled sample dataset with{" "}
          <code>python backend/sample_data/generate_sample_data.py</code>, then upload the resulting
          <code> student_marks_sample.csv</code> here.
        </p>
      </div>
    </div>
  );
}
