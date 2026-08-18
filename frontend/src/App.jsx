import { useState } from "react";
import { HashRouter, Routes, Route, NavLink, Navigate } from "react-router-dom";

import UploadPage from "./pages/UploadPage.jsx";
import OverviewPage from "./pages/OverviewPage.jsx";
import PerformancePage from "./pages/PerformancePage.jsx";
import TrendsPage from "./pages/TrendsPage.jsx";
import ComparativePage from "./pages/ComparativePage.jsx";
import FairnessPage from "./pages/FairnessPage.jsx";
import PredictionsPage from "./pages/PredictionsPage.jsx";
import RecommendationsPage from "./pages/RecommendationsPage.jsx";

// Top-level app state: which dataset is currently loaded, and its
// analysis report. Lifted here (rather than into a state library) since
// this is a small, single-workflow app — one dataset "active" at a time.
// If you outgrow this, swap for React Context or a small store (zustand).
export default function App() {
  const [datasetId, setDatasetId] = useState(null);
  const [report, setReport] = useState(null);
  const [filename, setFilename] = useState("");

  const hasData = Boolean(report);

  const navItems = [
    { to: "/", label: "Upload", always: true },
    { to: "/overview", label: "Overview" },
    { to: "/performance", label: "Performance" },
    { to: "/trends", label: "Trends" },
    { to: "/comparative", label: "Comparisons" },
    { to: "/fairness", label: "Equity" },
    { to: "/predictions", label: "Predictions" },
    { to: "/recommendations", label: "Recommendations" },
  ];

  return (
    <HashRouter>
      <div className="app-shell">
        <aside className="sidebar">
          <h1>📊 Student Analytics</h1>
          <nav>
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) => (isActive ? "active" : "")}
                onClick={(e) => {
                  if (!item.always && !hasData) e.preventDefault();
                }}
                style={!item.always && !hasData ? { opacity: 0.4, pointerEvents: "none" } : {}}
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          {filename && (
            <div className="muted" style={{ padding: "16px 10px 0", wordBreak: "break-all" }}>
              Loaded: {filename}
            </div>
          )}
        </aside>

        <main className="main">
          <Routes>
            <Route
              path="/"
              element={
                <UploadPage
                  onLoaded={(id, rep, fname) => {
                    setDatasetId(id);
                    setReport(rep);
                    setFilename(fname);
                  }}
                  datasetId={datasetId}
                />
              }
            />
            {hasData ? (
              <>
                <Route path="/overview" element={<OverviewPage report={report} />} />
                <Route path="/performance" element={<PerformancePage report={report} />} />
                <Route path="/trends" element={<TrendsPage report={report} />} />
                <Route path="/comparative" element={<ComparativePage report={report} />} />
                <Route path="/fairness" element={<FairnessPage report={report} />} />
                <Route
                  path="/predictions"
                  element={<PredictionsPage report={report} />}
                />
                <Route
                  path="/recommendations"
                  element={<RecommendationsPage report={report} datasetId={datasetId} />}
                />
              </>
            ) : (
              <Route path="*" element={<Navigate to="/" replace />} />
            )}
          </Routes>
        </main>
      </div>
    </HashRouter>
  );
}
