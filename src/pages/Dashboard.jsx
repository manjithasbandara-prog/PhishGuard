import { useEffect, useState } from "react";
import { loadDashboard } from "../services/api.js";

const riskOrder = ["safe", "suspicious", "dangerous", "unknown"];
const dateLocales = { en: "en-US", si: "si-LK", ta: "ta-LK" };

export default function Dashboard({ language, t }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    loadDashboard(language)
      .then((result) => {
        if (active) setData(result);
      })
      .catch(() => {
        if (active) setError(true);
      });
    return () => { active = false; };
  }, [language]);

  if (error) {
    return <main className="page-wrap feature-page"><p className="form-error" role="alert">{t.dashboard.error}</p></main>;
  }
  if (!data) {
    return <main className="page-wrap feature-page"><p role="status">{t.dashboard.loading}</p></main>;
  }
  const maxDaily = Math.max(1, ...data.scansPerDay.map((day) => day.count));
  const hasData = data.totalScans > 0;

  return (
    <main className="page-wrap feature-page">
      <header className="feature-page-heading">
        <p className="eyebrow">{t.nav.dashboard}</p>
        <h1>{t.dashboard.title}</h1>
        <p className="page-subtitle">{t.dashboard.copy}</p>
      </header>
      {!hasData ? <p className="history-off-notice">{t.dashboard.empty}</p> : null}
      <section className="dashboard-stat-grid">
        <article className="dashboard-stat-card"><span>{t.dashboard.totalScans}</span><strong>{data.totalScans}</strong></article>
        <article className="dashboard-stat-card"><span>{t.dashboard.threatsFound}</span><strong>{data.threatsFound}</strong></article>
      </section>
      <section className="dashboard-content-grid">
        <article className="feature-panel">
          <h2>{t.dashboard.riskBreakdown}</h2>
          <div className="risk-breakdown-list">
            {riskOrder.map((risk) => (
              <div className="risk-breakdown-row" key={risk}>
                <span>{t.risk[risk]}</span>
                <strong>{data.riskBreakdown[risk] ?? 0}</strong>
              </div>
            ))}
          </div>
        </article>
        <article className="feature-panel">
          <h2>{t.dashboard.scamOfWeek}</h2>
          {data.scamOfWeek ? (
            <div className="scam-week-card">
              <strong>{data.scamOfWeek.name}</strong>
              <span>{data.scamOfWeek.count} {t.dashboard.count}</span>
            </div>
          ) : <p className="assessment-note">{t.dashboard.empty}</p>}
        </article>
        <article className="feature-panel">
          <h2>{t.dashboard.topScamTypes}</h2>
          {data.topScamTypes.length ? (
            <ol className="top-scam-list">
              {data.topScamTypes.map((pattern) => (
                <li key={pattern.code}><span>{pattern.name}</span><strong>{pattern.count}</strong></li>
              ))}
            </ol>
          ) : <p className="assessment-note">{t.dashboard.empty}</p>}
        </article>
        <article className="feature-panel daily-chart-panel">
          <h2>{t.dashboard.scansPerDay}</h2>
          <div className="daily-chart" role="img" aria-label={t.dashboard.scansPerDay}>
            {data.scansPerDay.map((day) => (
              <div className="daily-chart-row" key={day.date}>
                <span>{new Date(`${day.date}T12:00:00Z`).toLocaleDateString(dateLocales[language] ?? "en-US", { weekday: "short" })}</span>
                <div className="daily-chart-track"><span style={{ width: `${(day.count / maxDaily) * 100}%` }} /></div>
                <strong>{day.count}</strong>
              </div>
            ))}
          </div>
        </article>
      </section>
    </main>
  );
}
