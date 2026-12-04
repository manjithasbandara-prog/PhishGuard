import { useCallback, useEffect, useState } from "react";

const HISTORY_KEY = "phishguard.history";
const SAVE_HISTORY_KEY = "phishguard.saveHistory";
const THEME_KEY = "phishguard.theme";
const LANGUAGE_KEY = "phishguard.language";
const LANGUAGES = ["en", "ta", "si"];

function readHistory() {
  try {
    const stored = JSON.parse(localStorage.getItem(HISTORY_KEY) ?? "[]");
    return Array.isArray(stored) ? stored : [];
  } catch {
    return [];
  }
}

export function useHistory() {
  const [history, setHistory] = useState(readHistory);
  const [saveHistory, setSaveHistoryState] = useState(
    () => localStorage.getItem(SAVE_HISTORY_KEY) !== "false",
  );
  const [theme, setThemeState] = useState(
    () => localStorage.getItem(THEME_KEY) ?? "dark",
  );
  const [language, setLanguageState] = useState(() => {
    const stored = localStorage.getItem(LANGUAGE_KEY);
    return LANGUAGES.includes(stored) ? stored : "en";
  });

  useEffect(() => {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
  }, [history]);

  const addScan = useCallback((scan) => {
    setHistory((previous) => [scan, ...previous.filter((item) => item.id !== scan.id)]);
  }, []);

  const clearHistory = useCallback(() => setHistory([]), []);

  const setSaveHistory = useCallback((enabled) => {
    setSaveHistoryState(enabled);
    localStorage.setItem(SAVE_HISTORY_KEY, String(enabled));
    if (!enabled) {
      setHistory([]);
    }
  }, []);

  const setTheme = useCallback((nextTheme) => {
    setThemeState(nextTheme);
    localStorage.setItem(THEME_KEY, nextTheme);
  }, []);

  const setLanguage = useCallback((nextLanguage) => {
    if (!LANGUAGES.includes(nextLanguage)) return;
    setLanguageState(nextLanguage);
    localStorage.setItem(LANGUAGE_KEY, nextLanguage);
  }, []);

  return { history, addScan, clearHistory, saveHistory, setSaveHistory, theme, setTheme, language, setLanguage };
}
