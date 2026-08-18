export default function RecommendationList({ recommendations }) {
  if (!recommendations?.length) return <p className="muted">No recommendations available.</p>;
  return (
    <div>
      {recommendations.map((r, i) => (
        <div className={`rec ${r.priority}`} key={i}>
          <span className={`badge ${r.priority}`}>{r.priority}</span>{" "}
          <strong style={{ textTransform: "capitalize" }}>{r.category.replace("_", " ")}</strong>
          <div>{r.finding}</div>
          <div className="muted">{r.action}</div>
        </div>
      ))}
    </div>
  );
}
