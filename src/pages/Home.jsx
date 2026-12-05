import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowUpRight, History, Link2, ListChecks, ShieldCheck, Sparkles } from "lucide-react";
import SearchBar, { normalizeUrl } from "../components/SearchBar.jsx";
import QrScanner from "../components/QrScanner.jsx";
import { scanUrl } from "../services/api.js";

const featureIcons = [
  Link2,
  ListChecks,
  History,
];

export default function Home({ onScanComplete, saveHistory, language, t }) {
  const [isScanning, setIsScanning] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function handleScan(url) {
    setError("");
    setIsScanning(true);
    try {
      const scan = await scanUrl(url, language);
      onScanComplete(scan);
      navigate("/result", { state: { scan } });
    } catch (error) {
      setError(error?.code === "MODEL_UNAVAILABLE" ? t.app.modelUnavailable : t.app.scanError);
    } finally {
      setIsScanning(false);
    }
  }

  async function handleQrScan(decodedText) {
    const normalized = normalizeUrl(decodedText);
    if (!normalized) {
      setError(t.home.qrInvalid);
      return;
    }
    await handleScan(normalized);
  }

  return (
    <main className="home-page page-wrap">
      <section className="hero">
        <div className="hero-kicker"><span className="live-dot" /> {t.home.kicker}</div>
        <div className="hero-icon"><ShieldCheck size={35} strokeWidth={1.7} /></div>
        <h1>{t.home.headingFirst}<br /><span>{t.home.headingSecond}</span></h1>
        <p className="hero-copy">{t.home.copy}</p>
        <SearchBar onScan={handleScan} isScanning={isScanning} copy={t.search} />
        <QrScanner onScan={handleQrScan} disabled={isScanning} t={t} />
        {error ? <p className="scan-error" role="alert">{error}</p> : null}
        {isScanning ? <p className="scan-progress" role="status"><Sparkles size={15} /> {t.home.progress}</p> : null}
        <p className="privacy-note"><span className="privacy-lock">⌑</span> {t.home.privacy} <span className="privacy-separator">·</span> {t.home.privacyNote}</p>
      </section>
      <section className="features-section" aria-label={t.home.featuresAria}>
        <div className="features-topline"><span>{t.home.featuresLabel}</span><span>{t.home.featureCount}</span></div>
        <div className="feature-grid">
          {t.home.features.map(([title, description], index) => {
            const Icon = featureIcons[index];
            return (
              <article className="feature-card" key={title}>
                <div className="feature-card-head"><span className="feature-icon"><Icon size={19} /></span><span className="feature-number">0{index + 1}</span></div>
                <h2>{title}</h2>
                <p>{description}</p>
                <ArrowUpRight className="feature-arrow" size={16} />
              </article>
            );
          })}
        </div>
      </section>
      {!saveHistory ? <p className="history-disabled-note">{t.home.historyOff}</p> : null}
      <footer className="home-footer"><span>PhishGuard</span><span>{t.home.footer}</span><Link to="/about">{t.home.aboutLink}</Link></footer>
    </main>
  );
}
