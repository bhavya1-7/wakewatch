// Circular gauge (like the macOS Activity widgets). Turns orange/red under load.
export default function Ring({ value, label }) {
  const v = Math.max(0, Math.min(100, Number(value) || 0));
  const radius = 26;
  const circumference = 2 * Math.PI * radius;
  const tone = v >= 85 ? "hot" : v >= 60 ? "warm" : "ok";

  return (
    <div className="ring" role="img" aria-label={`${label} ${Math.round(v)} percent`}>
      <svg viewBox="0 0 64 64">
        <circle className="ring-track" cx="32" cy="32" r={radius} />
        <circle
          className={`ring-fill ${tone}`}
          cx="32"
          cy="32"
          r={radius}
          transform="rotate(-90 32 32)"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - v / 100)}
        />
      </svg>
      <div className="ring-text">
        <b>
          {Math.round(v)}
          <small>%</small>
        </b>
        <span>{label}</span>
      </div>
    </div>
  );
}
