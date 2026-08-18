export default function ComparativePage({ report }) {
  const { by_class, by_section } = report.comparative;
  const { subject_correlation, pca } = report.correlation;

  return (
    <div>
      <h2>Comparisons</h2>

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>By class</h3>
          <table>
            <thead><tr><th>Rank</th><th>Class</th><th>N students</th><th>Mean %</th></tr></thead>
            <tbody>
              {by_class.map((c) => (
                <tr key={c.class}><td>{c.rank}</td><td>{c.class}</td><td>{c.n_students}</td><td>{c.mean_pct}%</td></tr>
              ))}
            </tbody>
          </table>
        </div>
        {by_section.length > 0 && (
          <div className="card">
            <h3 style={{ marginTop: 0 }}>By section</h3>
            <table>
              <thead><tr><th>Rank</th><th>Section</th><th>N students</th><th>Mean %</th></tr></thead>
              <tbody>
                {by_section.map((c) => (
                  <tr key={c.section}><td>{c.rank}</td><td>{c.section}</td><td>{c.n_students}</td><td>{c.mean_pct}%</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {subject_correlation.subjects.length > 1 && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Subject correlation matrix ({subject_correlation.method})</h3>
          <p className="muted">How closely a student's performance in one subject tracks another.</p>
          <table>
            <thead>
              <tr>
                <th></th>
                {subject_correlation.subjects.map((s) => <th key={s}>{s}</th>)}
              </tr>
            </thead>
            <tbody>
              {subject_correlation.matrix.map((row, i) => (
                <tr key={i}>
                  <th>{subject_correlation.subjects[i]}</th>
                  {row.map((v, j) => (
                    <td key={j} style={{ background: cellColor(v) }}>{v ?? "—"}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {pca && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Principal component analysis</h3>
          <p className="muted">
            {pca.n_students_used} students with complete subject coverage &middot; total variance explained:{" "}
            {pca.total_variance_explained_pct}%
          </p>
          <table>
            <thead><tr><th>Component</th><th>Variance explained</th><th>Top loading subjects</th></tr></thead>
            <tbody>
              {pca.components.map((c) => (
                <tr key={c.component}>
                  <td>PC{c.component}</td>
                  <td>{c.explained_variance_pct}%</td>
                  <td className="muted">
                    {c.top_loading_subjects.map((s) => `${s.subject} (${s.loading})`).join(", ")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function cellColor(v) {
  if (v === null || v === undefined) return "transparent";
  const intensity = Math.min(Math.abs(v), 1);
  return v >= 0
    ? `rgba(43,108,176,${intensity * 0.35})`
    : `rgba(197,48,48,${intensity * 0.35})`;
}
