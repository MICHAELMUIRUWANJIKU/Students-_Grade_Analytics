import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from "recharts";

const CLUSTER_COLORS = ["#2b6cb0", "#38a169", "#d69e2e", "#c53030", "#805ad5", "#319795"];

export default function PerformancePage({ report }) {
  const { top_bottom_performers, subject_summary, pass_fail_by_subject } = report.performance;
  const clustering = report.clustering;
  const outliers = report.outliers;

  const passFailData = Object.entries(pass_fail_by_subject).map(([subject, v]) => ({
    subject,
    pass: v.pass_rate_pct,
    fail: Math.round((100 - v.pass_rate_pct) * 100) / 100,
  }));

  return (
    <div>
      <h2>Performance</h2>

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Top performers</h3>
          <table>
            <thead><tr><th>Student</th><th>Mean %</th><th>N</th></tr></thead>
            <tbody>
              {top_bottom_performers.top.map((s) => (
                <tr key={s.student_id}>
                  <td>{s.student_name || s.student_id}</td>
                  <td>{s.mean_pct}%</td>
                  <td>{s.n_assessments}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Bottom performers</h3>
          <table>
            <thead><tr><th>Student</th><th>Mean %</th><th>N</th></tr></thead>
            <tbody>
              {top_bottom_performers.bottom.map((s) => (
                <tr key={s.student_id}>
                  <td>{s.student_name || s.student_id}</td>
                  <td>{s.mean_pct}%</td>
                  <td>{s.n_assessments}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Pass rate by subject</h3>
        <table>
          <thead><tr><th>Subject</th><th>Pass rate</th><th>N records</th></tr></thead>
          <tbody>
            {passFailData.map((d) => (
              <tr key={d.subject}><td>{d.subject}</td><td>{d.pass}%</td><td>{pass_fail_by_subject[d.subject].n}</td></tr>
            ))}
          </tbody>
        </table>
      </div>

      {clustering && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Performance segments (clustering)</h3>
          <p className="muted">
            {clustering.n_students_clustered} students grouped into {clustering.k} segments by their
            per-subject performance pattern.
            {clustering.n_students_excluded_incomplete_data > 0 &&
              ` ${clustering.n_students_excluded_incomplete_data} student(s) excluded (incomplete subject coverage).`}
          </p>
          <div style={{ display: "flex", gap: 24, flexWrap: "wrap" }}>
            <ResponsiveContainer width={260} height={220}>
              <PieChart>
                <Pie
                  data={clustering.clusters}
                  dataKey="n_students"
                  nameKey="cluster"
                  outerRadius={80}
                  label={(d) => `#${d.cluster} (${d.n_students})`}
                >
                  {clustering.clusters.map((c, i) => (
                    <Cell key={c.cluster} fill={CLUSTER_COLORS[i % CLUSTER_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <table style={{ flex: 1, minWidth: 300 }}>
              <thead><tr><th>Segment</th><th>N</th><th>Mean %</th><th>Profile</th></tr></thead>
              <tbody>
                {clustering.clusters.map((c) => (
                  <tr key={c.cluster}>
                    <td>#{c.cluster}</td>
                    <td>{c.n_students}</td>
                    <td>{c.mean_overall_pct}%</td>
                    <td className="muted">
                      {Object.entries(c.subject_profile).map(([s, v]) => `${s}: ${v}`).join(", ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {outliers?.length > 0 && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Outliers ({outliers.length})</h3>
          <table>
            <thead><tr><th>Student</th><th>Subject</th><th>Score</th><th>Direction</th></tr></thead>
            <tbody>
              {outliers.slice(0, 20).map((o, i) => (
                <tr key={i}>
                  <td>{o.student_id}</td><td>{o.subject}</td><td>{o.pct_score}%</td>
                  <td>{o.direction === "low" ? "⚠ Unusually low" : "★ Unusually high"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {outliers.length > 20 && <p className="muted">Showing 20 of {outliers.length}.</p>}
        </div>
      )}
    </div>
  );
}
