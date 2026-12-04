import { useState } from "react";
import { NavLink } from "react-router-dom";
import { Menu, Shield, X } from "lucide-react";
import SettingsPanel from "./SettingsPanel.jsx";

export default function Navbar({ settings, onClearHistory, t }) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <header className="topbar">
        <div className="nav-inner">
          <NavLink to="/" className="brand" aria-label={`PhishGuard — ${t.nav.home}`} onClick={() => setIsOpen(false)}>
            <span className="brand-mark"><Shield size={20} strokeWidth={2.2} /></span>
            <span>phish<span>guard</span></span>
          </NavLink>
          <nav className="main-nav" aria-label={t.nav.main}>
            <NavLink to="/" end>{t.nav.home}</NavLink>
            <NavLink to="/history">{t.nav.history}</NavLink>
          </nav>
          <div className="nav-actions">
            <label className="language-picker">
              <span className="sr-only">{t.nav.language}</span>
              <select className="language-select" value={settings.language} onChange={(event) => settings.setLanguage(event.target.value)} aria-label={t.nav.language}>
                <option value="en">English</option>
                <option value="ta">தமிழ்</option>
                <option value="si">සිංහල</option>
              </select>
            </label>
            <button className="menu-toggle" onClick={() => setIsOpen(true)} aria-label={t.nav.openMenu} aria-expanded={isOpen}>
            <Menu size={21} />
            </button>
          </div>
        </div>
      </header>
      {isOpen ? (
        <div className="panel-backdrop" onMouseDown={(event) => {
          if (event.target === event.currentTarget) setIsOpen(false);
        }}>
          <aside className="settings-panel" aria-label={t.nav.settingsPanel}>
            <div className="panel-header">
              <span className="panel-title">{t.nav.menuTitle}</span>
                <button className="icon-button" onClick={() => setIsOpen(false)} aria-label={t.nav.closeSettings}>
                <X size={20} />
              </button>
            </div>
            <div className="panel-mobile-links">
                <NavLink to="/" end onClick={() => setIsOpen(false)}>{t.nav.home}</NavLink>
                <NavLink to="/history" onClick={() => setIsOpen(false)}>{t.nav.history}</NavLink>
            </div>
              <SettingsPanel settings={settings} onClearHistory={onClearHistory} t={t} />
          </aside>
        </div>
      ) : null}
    </>
  );
}
