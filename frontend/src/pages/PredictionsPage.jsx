import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import StatBox from "../components/StatBox.jsx";

export default function PredictionsPage({ report }) {
  const model = report.predictive_model;

  if (!model) {
    return (
      <div>
        <h2>Predictions</h2>
        <p className="muted">Predictive modeling is disabled in config.yaml.</p>
      </div>
    );
  }

  if (model.status !== "ok") {
    return (
      <div>
        <h2>Predictions</h2>
        <p className="muted">Model skipped: {model.reason}</p>
      </div>
    );
  }

  const importanceData = model.feature_importances.map((f) => ({ subject: f.subject, importance: f.importance }));

  return (
    <div>
      <h2>Predictions</h2>
      <p className="muted">
        Predicts overall pass/fail per student using a <strong>{model.algorithm.replace("_", " ")}</strong> model
        trained on per-subject scores.
      </p>

      <div className="grid grid-4">
        <StatBox label="Students used" value={model.n_students} />
        <StatBox label="CV accuracy" value={`${(model.cv_accuracy_mean * 100).toFixed(1)}%`} />
        <StatBox label="Test accuracy" value={`${(model.test_accuracy * 100).toFixed(1)}%`} />
        <StatBox label="Features" value={model.n_features} />
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Which subjects drive the prediction?</h3>
        <p className="muted">
          Permutation importance: how much accuracy drops when a subject's values are shuffled. Higher = more
          influential.
        </p>
        <ResponsiveContainer width="100%" height={Math.max(200, importanceData.length * 34)}>
          <BarChart data={importanceData} layout="vertical" margin={{ left: 40 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
            <XAxis type="number" fontSize={12} />
            <YAxis type="category" dataKey="subject" fontSize={12} width={100} />
            <Tooltip />
            <Bar dataKey="importance" fill="#2b6cb0" radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Sample predictions with explanations</h3>
        <table>
          <thead><tr><th>Student</th><th>Actual</th><th>Predicted</th><th>Correct</th><th>Key factors</th></tr></thead>
          <tbody>
            {model.sample_predictions_with_explanations.map((p, i) => (
              <tr key={i}>
                <td>{p.student_id}</td>
                <td>{p.actual}</td>
                <td>{p.predicted}</td>
                <td>{p.correct ? "✅" : "❌"}</td>
                <td className="muted">{p.key_factors.join("; ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
