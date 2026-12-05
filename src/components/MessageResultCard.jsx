import RiskBadge from "./RiskBadge.jsx";
import ScoreGauge from "./ScoreGauge.jsx";
import ResultActions from "./ResultActions.jsx";

function highlightedSegments(text, patterns) {
  const matches = patterns.flatMap((pattern) => pattern.matches);
  const ranges = matches
    .map(({ start, end }) => ({ start, end }))
    .sort((left, right) => left.start - right.start || left.end - right.end);
  const merged = [];
  for (const range of ranges) {
    const last = merged[merged.length - 1];
    if (last && range.start <= last.end) last.end = Math.max(last.end, range.end);
    else merged.push({ ...range });
  }
  const segments = [];
  let cursor = 0;
  for (const range of merged) {
    if (cursor < range.start) segments.push({ text: text.slice(cursor, range.start), highlighted: false });
    segments.push({ text: text.slice(range.start, range.end), highlighted: true });
    cursor = range.end;
  }
  if (cursor < text.length) segments.push({ text: text.slice(cursor), highlighted: false });
  return segments;
}

export default function MessageResultCard({ scan, language, t }) {
  return (
    <article className="result-card message-result-card">
      <div className="result-card-top">
        <div>
          <p className="eyebrow">{t.result.complete}</p>
          <h1>{t.result.found}</h1>
        </div>
        <RiskBadge riskLevel={scan.riskLevel} labels={t.risk} />
      </div>
      <div className="result-grid">
        <section className="result-section score-section">
          <ScoreGauge score={scan.score} t={t.score} />
        </section>
        <section className="result-section explanation-section">
          <h2>{t.result.assessment}</h2>
          <p>{scan.explanation}</p>
          <small className="assessment-note">{t.message.assessmentNote}</small>
        </section>
      </div>
      <section className="result-section message-text-section">
        <h2>{t.message.highlightedTitle}</h2>
        <p className="assessment-note">{t.message.highlightedHelp}</p>
        <pre className="highlighted-message">{highlightedSegments(scan.text, scan.patterns).map((segment, index) => (
          segment.highlighted
            ? <mark key={`${segment.text}-${index}`}>{segment.text}</mark>
            : <span key={`${segment.text}-${index}`}>{segment.text}</span>
        ))}</pre>
      </section>
      <section className="result-section message-pattern-section">
        <h2>{t.message.patternsTitle}</h2>
        {scan.patterns.length ? (
          <ul className="reason-list">
            {scan.patterns.map((pattern) => (
              <li key={pattern.code}>
                <span className="reason-dot" />
                <span>
                  <strong>{pattern.name}</strong> — {pattern.explanation}
                  <span className="phrase-list">{pattern.matches.map((match) => (
                    <code key={`${match.start}-${match.end}`}>{match.phrase}</code>
                  ))}</span>
                </span>
              </li>
            ))}
          </ul>
        ) : <p className="assessment-note">{t.message.noPatterns}</p>}
      </section>
      <section className="result-section message-links-section">
        <h2>{t.message.linksTitle}</h2>
        {scan.links.length ? (
          <div className="message-link-list">
            {scan.links.map((link, index) => (
              <article className="message-link-card" key={`${link.start}-${index}`}>
                <code className="message-link-text">{link.text}</code>
                {link.result ? (
                  <div className="message-link-result">
                    <RiskBadge riskLevel={link.result.riskLevel} compact labels={t.risk} />
                    <strong>{link.result.score}/100</strong>
                    <p>{link.result.explanation}</p>
                  </div>
                ) : <p className="form-error">{t.message.linkError}</p>}
              </article>
            ))}
          </div>
        ) : <p className="assessment-note">{t.message.noLinks}</p>}
      </section>
      <ResultActions scan={scan} language={language} t={t} />
      <p className="scanned-time">{t.result.scanned} {new Date(scan.scannedAt).toLocaleString(language)}</p>
    </article>
  );
}
