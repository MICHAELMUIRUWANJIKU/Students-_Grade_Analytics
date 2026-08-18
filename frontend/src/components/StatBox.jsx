export default function StatBox({ label, value }) {
  return (
    <div className="card stat-box">
      <div className="label">{label}</div>
      <div className="value">{value}</div>
    </div>
  );
}
