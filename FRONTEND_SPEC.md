# PhishGuard – Front-End Spec

PhishGuard is a web portal that assesses phishing risk from URL features using the trained model in the partner backend. It does not open submitted links or query external threat-intelligence services. **This document covers the front end.**

---

## 1. Tech Stack

- React + Vite
- Tailwind CSS (extend the theme with the palette below)
- React Router for navigation
- The frontend calls the partner FastAPI service through `src/services/api.js`
- Keep it simple and clean. Do not over-engineer.

---

## 2. Color Palette

| Role | Hex | Use |
|---|---|---|
| Darkest | `#021024` | Page background, navbar |
| Deep blue | `#052659` | Cards, panels, sidebar |
| Mid blue | `#5483B3` | Buttons, borders, active nav item |
| Soft blue | `#7DA0CA` | Secondary text, hover states |
| Light blue | `#C1E8FF` | Primary text on dark, highlights |

Risk colors (use only for risk badges, nothing else):
- Safe: green `#22C55E`
- Suspicious: amber `#F59E0B`
- Dangerous: red `#EF4444`

Style: dark theme, rounded corners (pill/rounded-2xl feel), soft shadows, subtle gradient from `#021024` to `#052659` on the background.

---

## 3. Pages (3 total)

### 3.1 Home (`/`)
- Centered hero: PhishGuard logo/name + tagline ("Paste a link. Know if it's safe.")
- Large search bar for the URL + a "Scan" button
- Basic validation: not empty, looks like a URL; show an inline error otherwise
- On submit: show a loading state, call `POST /api/scan`, then navigate to `/result`
- Below the bar: 3 small info cards describing URL feature analysis, explanations, and scan history

### 3.2 Result (`/result`)
Shows the scan result for the URL just submitted:
- The scanned URL (truncated if long, with a copy button)
- **Risk level badge**: Safe / Suspicious / Dangerous (with risk color)
- **Risk score** (0–100) shown as a progress bar or gauge
- **Simple explanation** and factual URL-feature observations, localized to the selected language
- **Source checked**: the PhishGuard URL model (not an external reputation database)
- Actions: "Scan another link" (goes to Home), "Save to history" (auto-saved by default)
- A short warning note: "Do not open the link if it is marked Suspicious or Dangerous."

### 3.3 History (`/history`)
- List/table of previous scans: URL, risk badge, score, date/time
- Click a row to reopen its result view
- Search/filter box and a filter dropdown by risk level
- "Clear history" button with a confirmation dialog
- Empty state when nothing has been scanned yet

---

## 4. Navbar (all pages)

- Left: logo + "PhishGuard"
- Center/right links: **Home**, **History** (highlight the active one with `#5483B3`)
- Far right: **3-bar (hamburger) settings button**
  - Opens a slide-in side panel or dropdown with:
    - Theme toggle (dark default, light optional)
    - Clear history
    - Save history on/off
    - About / version
  - Close on outside click or X
- Responsive: on mobile, links collapse into the hamburger menu

---

## 5. Suggested Folder Structure

```
src/
  components/
    Navbar.jsx
    SettingsPanel.jsx
    SearchBar.jsx
    RiskBadge.jsx
    ScoreGauge.jsx
    ResultCard.jsx
    HistoryTable.jsx
  pages/
    Home.jsx
    Result.jsx
    History.jsx
  services/
    api.js          // calls the PhishGuard API
  hooks/
    useHistory.js   // stores history in localStorage
  App.jsx
  main.jsx
  index.css
```

---

## 6. API Contract

The frontend calls `POST ${VITE_API_URL}/api/scan` with `{ "url": "https://example.com" }`. The backend returns:

```json
{
  "id": "uuid",
  "url": "https://example.com",
  "riskLevel": "safe",
  "modelRiskLevel": "safe",
  "score": 8,
  "phishingProbability": 0.08,
  "features": {
    "url_length": 19,
    "dot_count": 1,
    "hyphen_count": 0,
    "subdomain_count": 0,
    "has_https": 1,
    "has_ip": 0,
    "suspicious_keyword_count": 0
  },
  "reputation": {
    "provider": "google_safe_browsing",
    "status": "checked",
    "threatTypes": []
  },
  "scannedAt": "2026-12-01T10:30:00Z"
}
```

Model risk bands are `safe` below 35, `suspicious` from 35 through 69, and `dangerous` from 70. A Google Safe Browsing match raises the overall risk level to dangerous. The frontend turns returned URL features into localized reason text. History uses localStorage. Set the API base URL with `VITE_API_URL`; the local backend runs on port 8000. If configured, Google Safe Browsing receives the submitted full URL; a no-match is not proof that a site is safe.

---

## 7. UX Requirements

- Loading spinner/skeleton while scanning
- Localized error state if the backend cannot be reached or rejects a scan
- Fully responsive (mobile first)
- Accessible: proper labels, focus states, sufficient contrast
- Never auto-open or make the scanned URL clickable as a normal link (show as plain text, copy button only)
- Localized UI in English, Tamil, and Sinhala, selectable from the header and remembered on the device. Explanations and URL-feature reasons follow the selected language.
- Tamil and Sinhala wording should be reviewed by native speakers before production release.

---

## 8. Out of Scope

- Login / accounts
- Payment, admin dashboard, or extra pages
