import RecommendationList from "../components/RecommendationList.jsx";
import { htmlReportUrl, deidentifiedExportUrl } from "../api/client.js";

export default function RecommendationsPage({ report, datasetId }) {
  return (
    <div>
      <h2>Recommendations</h2>
      <RecommendationList recommendations={report.recommendations} />

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Export</h3>
        <div style={{ display: "flex", gap: 12 }}>
          <a className="btn" href={htmlReportUrl(datasetId)} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
            Open printable HTML report
          </a>
          <a
            className="btn"
            href={deidentifiedExportUrl(datasetId)}
            style={{ textDecoration: "none", background: "#4a5568" }}
          >
            Download de-identified CSV
          </a>
        </div>
        <p className="muted" style={{ marginTop: 10 }}>
          The de-identified export drops PII columns and hashes student IDs, per config.yaml's privacy
          settings — safe to share outside the school.
        </p>
      </div>
    </div>
  );
}
