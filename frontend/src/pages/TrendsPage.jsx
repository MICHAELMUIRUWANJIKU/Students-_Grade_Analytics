import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";

export default function TrendsPage({ report }) {
  const { cohort_trend, student_trends_sample } = report.trends;

  return (
    <div>
      <h2>Trends</h2>

      {cohort_trend.length > 0 ? (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Cohort progression over time</h3>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={cohort_trend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
              <XAxis dataKey={Object.keys(cohort_trend[0])[0]} fontSize={12} />
              <YAxis domain={[0, 100]} fontSize={12} />
              <Tooltip />
              <Line type="monotone" dataKey="mean_pct" stroke="#2b6cb0" strokeWidth={2} dot={{ r: 4 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <p className="muted">Not enough assessment-name/date structure to compute a cohort trend.</p>
      )}

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Student-subject trends (sample)</h3>
        <p className="muted">Slope = percentage points changed per assessment. Positive = improving.</p>
        <table>
          <thead>
            <tr><th>Student</th><th>Subject</th><th>N points</th><th>First</th><th>Last</th><th>Slope</th><th>Trend</th></tr>
          </thead>
          <tbody>
            {student_trends_sample.map((t, i) => (
              <tr key={i}>
                <td>{t.student_id}</td><td>{t.subject}</td><td>{t.n_points}</td>
                <td>{t.first_score}%</td><td>{t.last_score}%</td><td>{t.slope_pct_per_assessment}</td>
                <td>
                  {t.trend === "improving" && "📈 Improving"}
                  {t.trend === "declining" && "📉 Declining"}
                  {t.trend === "stable" && "➡ Stable"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
