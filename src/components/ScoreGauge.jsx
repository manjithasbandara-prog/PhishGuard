export default function ScoreGauge({ score, t }) {
  const safeScore = Math.min(100, Math.max(0, score));
  return (
    <div className="score-block">
      <div className="score-heading">
        <span>{t.title}</span>
        <strong>{safeScore}<small> / 100</small></strong>
      </div>
      <div
        className="score-track"
        role="progressbar"
        aria-label={t.aria}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={safeScore}
      >
        <span className={`score-fill score-fill-${safeScore >= 70 ? "high" : safeScore >= 35 ? "medium" : "low"}`} style={{ width: `${safeScore}%` }} />
      </div>
      <div className="score-labels"><span>{t.low}</span><span>{t.high}</span></div>
    </div>
  );
}
