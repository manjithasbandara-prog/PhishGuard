import { useState } from "react";
import { Check, Copy, ExternalLink, ShieldAlert } from "lucide-react";
import RiskBadge from "./RiskBadge.jsx";
import ScoreGauge from "./ScoreGauge.jsx";
import { getLocalizedAnalysis } from "../i18n.js";
import ResultActions from "./ResultActions.jsx";

const dateLocales = { en: "en-US", ta: "ta-LK", si: "si-LK" };

export default function ResultCard({ scan, language, t }) {
  const [copyStatus, setCopyStatus] = useState("");
  const analysis = scan.features
    ? getLocalizedAnalysis(scan.features, scan.riskLevel, language, scan.reputation?.status)
    : scan;
  const reputationLabels = {
    match: t.result.reputationMatch,
    checked: t.result.reputationChecked,
    not_configured: t.result.reputationNotConfigured,
    unavailable: t.result.reputationUnavailable,
  };

  async function copyUrl() {
    try {
      await navigator.clipboard.writeText(scan.url);
      setCopyStatus("copied");
      window.setTimeout(() => setCopyStatus(""), 1800);
    } catch {
      setCopyStatus("failed");
      window.setTimeout(() => setCopyStatus(""), 2500);
    }
  }

  return (
    <article className="result-card">
      <div className="result-card-top">
        <div>
          <p className="eyebrow">{t.result.complete}</p>
          <h1>{t.result.found}</h1>
        </div>
        <RiskBadge riskLevel={scan.riskLevel} labels={t.risk} />
      </div>
      <div className="scanned-url">
        <span className="url-icon"><ExternalLink size={17} /></span>
        <span className="url-value" title={scan.url}>{scan.url}</span>
        <button className="copy-button" onClick={copyUrl} aria-label={copyStatus === "copied" ? t.result.copiedLink : copyStatus === "failed" ? t.result.copyFailedLabel : t.result.copyLabel}>
          {copyStatus === "copied" ? <Check size={16} /> : <Copy size={16} />}
          <span>{copyStatus === "copied" ? t.result.copied : copyStatus === "failed" ? t.result.copyFailed : t.result.copy}</span>
        </button>
      </div>
      <div className="result-grid">
        <section className="result-section score-section">
          <ScoreGauge score={scan.score} t={t.score} />
        </section>
        <section className="result-section explanation-section">
          <h2>{t.result.assessment}</h2>
          <p>{analysis.explanation}</p>
          <small className="assessment-note">{t.result.assessmentNote}</small>
        </section>
      </div>
      <section className="result-section reasons-section">
        <h2>{t.result.reasons}</h2>
        <ul className="reason-list">
          {analysis.reasons.map((reason, index) => (
            <li key={typeof reason === "string" ? reason : `${reason.code}-${index}`}>
              <span className="reason-dot" />
              {typeof reason === "string" ? reason : reason.text}
            </li>
          ))}
        </ul>
      </section>
      <section className="result-section sources-section">
        <h2>{t.result.sources}</h2>
        <div className="source-list">
          {scan.sources.map((source) => (
            <span className={`source-chip${source.flagged ? " source-flagged" : ""}`} key={source.name}>
              <span className="source-indicator" />
              {source.kind === "model" ? t.result.urlModel : source.kind === "reputation" ? t.result.safeBrowsing : source.name}
              <small>{source.kind === "model" ? t.result.modelComplete : source.kind === "reputation" ? reputationLabels[source.status] : source.flagged ? t.result.flagged : t.result.clear}</small>
            </span>
          ))}
        </div>
      </section>
      {["suspicious", "dangerous"].includes(scan.riskLevel) ? (
        <div className={`warning-note warning-${scan.riskLevel}`}>
          <ShieldAlert size={18} />
          <span>{t.result.warning}</span>
        </div>
      ) : null}
      <ResultActions scan={scan} language={language} t={t} />
      <p className="scanned-time">{t.result.scanned} {new Date(scan.scannedAt).toLocaleString(dateLocales[language] ?? "en-US")}</p>
    </article>
  );
}
