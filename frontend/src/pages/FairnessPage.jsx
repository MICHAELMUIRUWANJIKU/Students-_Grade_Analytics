export default function FairnessPage({ report }) {
  const fairness = report.fairness;

  if (!fairness) {
    return (
      <div>
        <h2>Equity</h2>
        <p className="muted">Fairness analysis is disabled in config.yaml.</p>
      </div>
    );
  }

  return (
    <div>
      <h2>Equity</h2>
      <p className="muted">
        These findings describe outcome differences between groups, not their cause. Investigate context
        (curriculum access, assessment design, sample composition) before drawing conclusions.
      </p>

      {Object.entries(fairness).map(([attribute, result]) => (
        <div className="card" key={attribute}>
          <h3 style={{ marginTop: 0, textTransform: "capitalize" }}>{attribute.replace("_", " ")}</h3>
          {!result.available || !result.groups || Object.keys(result.groups).length === 0 ? (
            <p className="muted">Not enough data to compare subgroups for this attribute.</p>
          ) : (
            <>
              <table>
                <thead><tr><th>Group</th><th>N students</th><th>Mean %</th><th>Pass rate</th></tr></thead>
                <tbody>
                  {Object.entries(result.groups).map(([g, v]) => (
                    <tr key={g}>
                      <td>{g}</td><td>{v.n_students}</td><td>{v.mean_pct}%</td><td>{v.pass_rate_pct}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p style={{ marginTop: 12 }}>
                {result.flagged_for_review ? (
                  <span className="badge high">Flagged for review</span>
                ) : (
                  <span className="badge low">Within threshold</span>
                )}{" "}
                <span className="muted">{result.interpretation}</span>
              </p>
            </>
          )}
        </div>
      ))}
    </div>
  );
}
