import { useEffect, useState } from "react";
import { Route, Routes } from "react-router-dom";
import { useTranslation } from "react-i18next";
import Navbar from "./components/Navbar.jsx";
import History from "./pages/History.jsx";
import Home from "./pages/Home.jsx";
import Message from "./pages/Message.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Learn from "./pages/Learn.jsx";
import About from "./pages/About.jsx";
import Admin from "./pages/Admin.jsx";
import Result from "./pages/Result.jsx";
import { useHistory } from "./hooks/useHistory.js";
import { messages } from "./i18n.js";

export default function App() {
  const settings = useHistory();
  const { i18n } = useTranslation();
  const [currentScan, setCurrentScan] = useState(() => {
    try {
      return JSON.parse(sessionStorage.getItem("phishguard.currentScan") ?? "null");
    } catch {
      return null;
    }
  });

  useEffect(() => {
    document.documentElement.dataset.theme = settings.theme;
  }, [settings.theme]);

  const t = i18n.getResourceBundle(settings.language, "translation") ?? messages.en;

  useEffect(() => {
    i18n.changeLanguage(settings.language);
    document.documentElement.lang = settings.language;
    document.title = t.pageTitle;
  }, [i18n, settings.language, t.pageTitle]);

  function handleScanComplete(scan) {
    setCurrentScan(scan);
    if (scan.kind === "message") {
      sessionStorage.removeItem("phishguard.currentScan");
      if (settings.saveHistory) settings.addScan(maskMessageScan(scan));
    } else {
      sessionStorage.setItem("phishguard.currentScan", JSON.stringify(scan));
      if (settings.saveHistory) settings.addScan(scan);
    }
  }

  function maskMessageScan(scan) {
    const mask = (value) => value
      .replace(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, (match) => "*".repeat(match.length))
      .replace(/(^|[^\w])(\+?\d[\d\s().-]{5,}\d)(?!\w)/g, (_, prefix, number) => (
        prefix + number.replace(/\d/g, "*")
      ));
    return {
      ...scan,
      text: mask(scan.text),
      links: scan.links.map((link) => ({
        ...link,
        text: mask(link.text),
        result: link.result ? { ...link.result, url: mask(link.result.url) } : link.result,
      })),
    };
  }

  function clearHistory() {
    if (window.confirm(t.app.clearConfirmation)) {
      settings.clearHistory();
    }
  }

  return (
    <div className="app-shell">
      <Navbar settings={settings} onClearHistory={clearHistory} t={t} />
      <Routes>
        <Route path="/" element={<Home onScanComplete={handleScanComplete} saveHistory={settings.saveHistory} language={settings.language} t={t} />} />
        <Route path="/message" element={<Message onScanComplete={handleScanComplete} saveHistory={settings.saveHistory} language={settings.language} t={t} />} />
        <Route path="/dashboard" element={<Dashboard language={settings.language} t={t} />} />
        <Route path="/learn" element={<Learn t={t} />} />
        <Route path="/about" element={<About t={t} />} />
        <Route path="/admin" element={<Admin t={t} />} />
        <Route path="/result/:scanId?" element={<Result history={settings.history} currentScan={currentScan} language={settings.language} t={t} />} />
        <Route path="/history" element={<History history={settings.history} onClearHistory={clearHistory} saveHistory={settings.saveHistory} language={settings.language} t={t} />} />
        <Route path="*" element={<Home onScanComplete={handleScanComplete} saveHistory={settings.saveHistory} language={settings.language} t={t} />} />
      </Routes>
    </div>
  );
}
