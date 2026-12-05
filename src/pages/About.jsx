import { Link } from "react-router-dom";
import { ArrowRight, Info } from "lucide-react";

export default function About({ t }) {
  return (
    <main className="page-wrap feature-page about-page">
      <header className="feature-page-heading">
        <p className="eyebrow"><Info size={14} /> PhishGuard</p>
        <h1>{t.about.title}</h1>
      </header>
      <section className="feature-panel">
        <h2>{t.about.howTitle}</h2>
        <p>{t.about.howCopy}</p>
      </section>
      <section className="feature-panel">
        <h2>{t.about.dataTitle}</h2>
        <ul>{t.about.dataSources.map((source, index) => <li key={`source-${index}`}>{source}</li>)}</ul>
      </section>
      <section className="feature-panel">
        <h2>{t.about.limitsTitle}</h2>
        <ul>{t.about.limitations.map((limitation, index) => <li key={`limitation-${index}`}>{limitation}</li>)}</ul>
      </section>
      <Link className="primary-link" to="/admin">{t.about.adminLink} <ArrowRight size={16} /></Link>
    </main>
  );
}
