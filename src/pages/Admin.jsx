import { useState } from "react";
import { loadAdminReports, reviewAdminReport } from "../services/api.js";

export default function Admin({ t }) {
  const [password, setPassword] = useState("");
  const [reports, setReports] = useState([]);
  const [hasLoaded, setHasLoaded] = useState(false);
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  async function loadReports(event) {
    event.preventDefault();
    setError("");
    setReports([]);
    setHasLoaded(false);
    setIsLoading(true);
    try {
      setReports(await loadAdminReports(password));
      setHasLoaded(true);
    } catch {
      setError(t.admin.loginError);
    } finally {
      setIsLoading(false);
    }
  }

  async function updateReport(reportId, status) {
    setError("");
    try {
      await reviewAdminReport(password, reportId, status);
      setReports((previous) => previous.filter((report) => report.id !== reportId));
    } catch {
      setError(t.admin.reviewError);
    }
  }

  return (
    <main className="page-wrap feature-page admin-page">
      <header className="feature-page-heading">
        <p className="eyebrow">{t.nav.settingsPanel}</p>
        <h1>{t.admin.title}</h1>
        <p className="page-subtitle">{t.admin.copy}</p>
      </header>
      <form className="admin-login-form" onSubmit={loadReports}>
        <label htmlFor="admin-password">{t.admin.password}</label>
        <input
          id="admin-password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          placeholder={t.admin.passwordPlaceholder}
          required
        />
        <button className="scan-button" type="submit" disabled={isLoading}>{t.admin.login}</button>
      </form>
      {error ? <p className="form-error" role="alert">{error}</p> : null}
      {reports.length ? (
        <section className="admin-report-list" aria-label={t.admin.pending}>
          {reports.map((report) => (
            <article className="feature-panel admin-report" key={report.id}>
              <code>{report.url}</code>
              <p><strong>{t.actions.categories[report.category] ?? report.category}</strong></p>
              {report.note ? <p><strong>{t.admin.noteLabel}:</strong> {report.note}</p> : null}
              <p className="assessment-note">{t.admin.dateLabel}: {new Date(report.createdAt).toLocaleString()}</p>
              <div className="admin-report-actions">
                <button className="scan-button" type="button" onClick={() => updateReport(report.id, "confirmed")}>{t.admin.confirm}</button>
                <button className="secondary-button" type="button" onClick={() => updateReport(report.id, "rejected")}>{t.admin.reject}</button>
              </div>
            </article>
          ))}
        </section>
      ) : hasLoaded ? (
        <p className="assessment-note">{t.admin.noReports}</p>
      ) : null}
    </main>
  );
}
