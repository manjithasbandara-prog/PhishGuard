import { useState } from "react";
import { submitReport } from "../services/api.js";

export default function ReportForm({ url, initialReports = 0, t }) {
  const [isOpen, setIsOpen] = useState(false);
  const [category, setCategory] = useState("phishing");
  const [note, setNote] = useState("");
  const [error, setError] = useState("");
  const [sent, setSent] = useState(false);
  const [count, setCount] = useState(initialReports);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setIsSubmitting(true);
    try {
      const result = await submitReport({ url, category, note });
      setCount(result.count);
      setSent(true);
      setIsOpen(false);
    } catch {
      setError(t.actions.reportError);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="report-control">
      {count > 0 ? (
        <p className="community-report-label">
          <strong>{t.actions.community}</strong>
          <span>{t.actions.reportCount.replace("{{count}}", count)}</span>
        </p>
      ) : null}
      {sent ? <p className="form-success" role="status">{t.actions.reportSent}</p> : null}
      {!isOpen ? (
        <button className="secondary-button" type="button" onClick={() => setIsOpen(true)}>
          {t.actions.report}
        </button>
      ) : (
        <form className="report-form" onSubmit={handleSubmit}>
          <h3>{t.actions.reportTitle}</h3>
          <label>
            {t.actions.category}
            <select value={category} onChange={(event) => setCategory(event.target.value)}>
              {Object.entries(t.actions.categories).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </label>
          <label>
            {t.actions.note}
            <textarea
              value={note}
              onChange={(event) => setNote(event.target.value)}
              placeholder={t.actions.notePlaceholder}
              maxLength={1000}
              rows={3}
            />
          </label>
          {error ? <p className="form-error" role="alert">{error}</p> : null}
          <div className="report-form-actions">
            <button className="scan-button" type="submit" disabled={isSubmitting}>
              {t.actions.sendReport}
            </button>
            <button className="secondary-button" type="button" onClick={() => setIsOpen(false)}>
              {t.result.back}
            </button>
          </div>
        </form>
      )}
      {error && !isOpen ? <p className="form-error" role="alert">{error}</p> : null}
    </div>
  );
}
