import { useMemo, useState } from "react";
import { ArrowUpRight, Search } from "lucide-react";
import { useNavigate } from "react-router-dom";
import RiskBadge from "./RiskBadge.jsx";

const dateLocales = { en: "en-US", ta: "ta-LK", si: "si-LK" };

export default function HistoryTable({ history, language, risk, t }) {
  const [query, setQuery] = useState("");
  const [riskFilter, setRiskFilter] = useState("all");
  const navigate = useNavigate();

  const filteredHistory = useMemo(() => history.filter((scan) => {
    const scanLabel = scan.kind === "message"
      ? `${t.messageScan}: ${scan.text}`
      : (scan.url ?? "");
    const matchesQuery = scanLabel.toLowerCase().includes(query.trim().toLowerCase());
    return matchesQuery && (riskFilter === "all" || scan.riskLevel === riskFilter);
  }), [history, query, riskFilter, t.messageScan]);

  return (
    <>
      <div className="history-controls">
        <label className="history-search">
          <Search size={18} aria-hidden="true" />
          <span className="sr-only">{t.searchLabel}</span>
          <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t.searchPlaceholder} />
        </label>
        <label className="filter-select">
          <span className="sr-only">{t.riskLabel}</span>
          <select value={riskFilter} onChange={(event) => setRiskFilter(event.target.value)}>
            <option value="all">{t.allRisks}</option>
            <option value="safe">{risk.safe}</option>
            <option value="suspicious">{risk.suspicious}</option>
            <option value="dangerous">{risk.dangerous}</option>
            <option value="unknown">{risk.unknown}</option>
          </select>
        </label>
      </div>
      {filteredHistory.length ? (
        <div className="history-list">
          <div className="history-table-head">{t.columns.map((column) => <span key={column}>{column}</span>)}<span /></div>
          {filteredHistory.map((scan) => (
            <button className="history-row" key={scan.id} onClick={() => navigate(`/result/${scan.id}`, { state: { scan } })}>
              <span className="history-url" title={scan.kind === "message" ? t.messageScan : scan.url}>
                {scan.kind === "message" ? `${t.messageScan}: ${scan.text.slice(0, 100)}` : scan.url}
              </span>
              <span className="history-risk"><RiskBadge riskLevel={scan.riskLevel} compact labels={risk} /></span>
              <span className="history-score">{scan.score}<small>/100</small></span>
              <span className="history-date">{new Date(scan.scannedAt).toLocaleDateString(dateLocales[language] ?? "en-US", { month: "short", day: "numeric", year: "numeric" })}<small>{new Date(scan.scannedAt).toLocaleTimeString(dateLocales[language] ?? "en-US", { hour: "numeric", minute: "2-digit" })}</small></span>
              <span className="row-arrow"><ArrowUpRight size={17} /></span>
            </button>
          ))}
        </div>
      ) : (
        <div className="no-results">
          <Search size={22} />
          <strong>{t.noMatches}</strong>
          <p>{t.tryAgain}</p>
        </div>
      )}
    </>
  );
}
