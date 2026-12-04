import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, ArrowRight, Shield } from "lucide-react";
import ResultCard from "../components/ResultCard.jsx";

export default function Result({ history, currentScan, language, t }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { scanId } = useParams();
  const scan = location.state?.scan
    ?? history.find((item) => item.id === scanId)
    ?? (currentScan?.id === scanId || !scanId ? currentScan : null);

  if (!scan) {
    return (
      <main className="page-wrap missing-result">
        <div className="empty-icon"><Shield size={27} /></div>
        <h1>{t.result.missingTitle}</h1>
        <p>{t.result.missingCopy}</p>
        <Link className="primary-link" to="/">{t.result.scanLink} <ArrowRight size={17} /></Link>
      </main>
    );
  }

  return (
    <main className="page-wrap result-page">
      <button className="back-link" onClick={() => navigate("/")}><ArrowLeft size={16} /> {t.result.back}</button>
      <ResultCard scan={scan} language={language} t={t} />
    </main>
  );
}
