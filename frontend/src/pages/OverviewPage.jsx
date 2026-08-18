import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import StatBox from "../components/StatBox.jsx";

export default function OverviewPage({ report }) {
  const { overall, by_subject, missing_data, histogram } = report.descriptive;

  const histData = histogram.bin_edges.slice(0, -1).map((edge, i) => ({
    range: `${Math.round(edge)}-${Math.round(histogram.bin_edges[i + 1])}`,
    count: histogram.counts[i],
  }));

  const missingCols = Object.entries(missing_data).filter(([, v]) => v.n_missing > 0);

  return (
    <div>
      <h2>Overview</h2>

      <div className="grid grid-4">
        <StatBox label="Mean score" value={`${overall.mean}%`} />
        <StatBox label="Median score" value={`${overall.median}%`} />
        <StatBox label="Std deviation" value={overall.std} />
        <StatBox label="Records analyzed" value={overall.n} />
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Score distribution</h3>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={histData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
            <XAxis dataKey="range" fontSize={12} />
            <YAxis fontSize={12} />
            <Tooltip />
            <Bar dataKey="count" fill="#2b6cb0" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>By subject</h3>
        <table>
          <thead>
            <tr>
              <th>Subject</th><th>N</th><th>Mean</th><th>Median</th><th>Std</th><th>Min</th><th>Max</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(by_subject).map(([subject, s]) => (
              <tr key={subject}>
                <td>{subject}</td><td>{s.n}</td><td>{s.mean}%</td><td>{s.median}%</td>
                <td>{s.std}</td><td>{s.min}%</td><td>{s.max}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {missingCols.length > 0 && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Missing data</h3>
          <table>
            <thead><tr><th>Column</th><th>Missing</th><th>%</th></tr></thead>
            <tbody>
              {missingCols.map(([col, v]) => (
                <tr key={col}><td>{col}</td><td>{v.n_missing}</td><td>{v.pct_missing}%</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
