import { Link } from "react-router-dom";
import { ArrowRight, Clock3, Shield } from "lucide-react";
import HistoryTable from "../components/HistoryTable.jsx";

export default function History({ history, onClearHistory, saveHistory, language, t }) {
  const hasHistory = history.length > 0;
  return (
    <main className="page-wrap history-page">
      <div className="history-title-row">
        <div>
          <p className="eyebrow"><Clock3 size={14} /> {t.history.eyebrow}</p>
          <h1>{t.history.title}</h1>
          <p className="page-subtitle">{t.history.subtitle}</p>
        </div>
        {hasHistory ? <button className="clear-history-button" onClick={onClearHistory}>{t.history.clear}</button> : null}
      </div>
      {!saveHistory ? (
        <div className="history-off-notice">{t.history.savingOff}</div>
      ) : null}
      {hasHistory ? <HistoryTable history={history} language={language} risk={t.risk} t={t.history} /> : (
        <section className="history-empty">
          <div className="empty-icon"><Shield size={25} /></div>
          <h2>{t.history.emptyTitle}</h2>
          <p>{t.history.emptyCopy}</p>
          <Link to="/" className="primary-link">{t.history.firstLink} <ArrowRight size={17} /></Link>
        </section>
      )}
    </main>
  );
}
