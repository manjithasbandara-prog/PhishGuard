import { Info, Moon, Sun, Trash2 } from "lucide-react";

export default function SettingsPanel({ settings, onClearHistory, t }) {
  const { theme, setTheme, saveHistory, setSaveHistory, language, setLanguage } = settings;

  return (
    <div className="settings-content">
      <p className="settings-caption">{t.settings.preferences}</p>
      <div className="setting-row language-setting">
        <span className="setting-icon"><span aria-hidden="true">文</span></span>
        <label className="setting-copy" htmlFor="settings-language"><strong>{t.nav.language}</strong></label>
        <select id="settings-language" className="settings-language-select" value={language} onChange={(event) => setLanguage(event.target.value)}>
          <option value="en">English</option>
          <option value="ta">தமிழ்</option>
          <option value="si">සිංහල</option>
        </select>
      </div>
      <div className="setting-row">
        <span className="setting-icon">{theme === "dark" ? <Moon size={18} /> : <Sun size={18} />}</span>
        <span className="setting-copy"><strong>{t.settings.appearance}</strong><small>{theme === "dark" ? t.settings.darkTheme : t.settings.lightTheme}</small></span>
        <button className="switch-button" role="switch" aria-checked={theme === "light"} aria-label={t.settings.toggleTheme} onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
          <span />
        </button>
      </div>
      <div className="setting-row">
        <span className="setting-icon history-icon"><span className="history-check">✓</span></span>
        <span className="setting-copy"><strong>{t.settings.scanHistory}</strong><small>{saveHistory ? t.settings.savedOnDevice : t.settings.notSaved}</small></span>
        <button className="switch-button" role="switch" aria-checked={saveHistory} aria-label={t.settings.toggleHistory} onClick={() => setSaveHistory(!saveHistory)}>
          <span />
        </button>
      </div>
      <button className="setting-action" onClick={onClearHistory}>
        <Trash2 size={17} /><span>{t.settings.clearHistory}</span>
      </button>
      <div className="about-card">
        <Info size={17} />
        <div><strong>{t.settings.about}</strong><p>{t.settings.aboutCopy}<br />{t.settings.version}</p></div>
      </div>
      <p className="panel-footnote">{t.settings.footnote}</p>
    </div>
  );
}
