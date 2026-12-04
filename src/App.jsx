import { useEffect, useState } from "react";
import { Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar.jsx";
import History from "./pages/History.jsx";
import Home from "./pages/Home.jsx";
import Result from "./pages/Result.jsx";
import { useHistory } from "./hooks/useHistory.js";
import { messages } from "./i18n.js";

export default function App() {
  const settings = useHistory();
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

  const t = messages[settings.language];

  useEffect(() => {
    document.documentElement.lang = settings.language;
    document.title = t.pageTitle;
  }, [settings.language, t.pageTitle]);

  function handleScanComplete(scan) {
    setCurrentScan(scan);
    sessionStorage.setItem("phishguard.currentScan", JSON.stringify(scan));
    if (settings.saveHistory) settings.addScan(scan);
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
        <Route path="/result/:scanId?" element={<Result history={settings.history} currentScan={currentScan} language={settings.language} t={t} />} />
        <Route path="/history" element={<History history={settings.history} onClearHistory={clearHistory} saveHistory={settings.saveHistory} language={settings.language} t={t} />} />
        <Route path="*" element={<Home onScanComplete={handleScanComplete} saveHistory={settings.saveHistory} language={settings.language} t={t} />} />
      </Routes>
    </div>
  );
}
