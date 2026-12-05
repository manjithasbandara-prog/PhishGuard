# PhishGuard

PhishGuard is a web app for checking a URL against phishing indicators and explaining the result. It includes a React interface and a small Flask API backed by SQLite.

> **Important:** PhishGuard is a proof of concept, not a security guarantee. It does not open submitted links or call live reputation services. A URL marked Safe or not found in the available data may still be unsafe. Do not use this demo as the sole basis for security decisions.

## Features

- Scan a URL and view a risk level, score, explanation, and detected warning signs.
- Scan pasted email, SMS, or chat messages for links and configurable scam phrases.
- Upload QR-code images for browser-side decoding, then scan the decoded URL normally.
- Review anonymous scan statistics, learn phishing-safety tips, and report suspicious links.
- Combine blocklist and URL-pattern checks with a bundled URL-feature classifier.
- Review previous scans in browser history.
- Use the interface in English, Tamil, or Sinhala, with dark and light themes.
- Run locally with built-in demo data, or optionally refresh the backend's lists.

## Tech stack

- **Frontend:** React, Vite, React Router, react-i18next, Tailwind CSS
- **Backend:** Python, Flask, SQLite, scikit-learn

## Requirements

- Node.js and npm
- Python 3.9 or newer, with `pip`

## Run locally

Clone the repository and open its root directory. Start the backend and frontend in separate terminals.

### 1. Start the backend

In PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

The API will be available at `http://localhost:5000`. On first run, it creates `backend/phishguard.sqlite3` and adds offline demo entries.

### 2. Start the frontend

In a second terminal, from the repository root:

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Open the local URL printed by Vite (usually `http://localhost:5173`). The frontend uses `VITE_API_URL` as the API origin; its default is `http://localhost:5000`. If the backend runs elsewhere, update this value in `.env` and restart Vite.

## Optional: refresh the data lists

The built-in seed data keeps the app usable offline. To load current public lists, run this from the `backend` directory while the backend is stopped:

```powershell
python load_data.py
```

The loader downloads phishing URLs and domains from [Phishing.Database](https://phish.co.za/) and trusted domains from [Tranco](https://tranco-list.eu/). It keeps the existing data and seeds if a download fails. The Tranco loader imports up to the first 100,000 domains. Review the source lists' licenses and terms before redistributing downloaded data.

## API

The frontend sends scan requests to the backend:

```http
POST /scan
Content-Type: application/json

{"url":"example.com","lang":"en"}
```

`lang` is optional and accepts `en`, `si`, or `ta` (default: `en`). The backend normalizes the URL and returns its risk level, score, explanation, structured reasons, scan timestamp, provider statuses, and community-report counts. Each reason has a stable `code`, interpolation `params`, and localized `text`. UI translations live in `src/locales/{en,si,ta}/translation.json` and the feature-specific `features.json` files; Sinhala and Tamil feature text is marked for native-speaker review.

`POST /scan-message` accepts `{"text":"...","lang":"en"}`. It extracts links (including links without a scheme), runs each through the URL scanner, and returns detected scam-pattern phrases with character offsets for highlighting. Rules are editable in `backend/rules/scam_patterns.json`; the Sinhala and Tamil keywords remain review placeholders. Message contents and scanned URLs are not written to backend scan statistics. If browser history saving is enabled, the browser keeps a local copy with email addresses and phone digits masked.

`POST /report` accepts a normalized URL, a category, and an optional note. Reports contain no identity field and are rate limited to five per IP address per hour in process memory. Pending community reports are labeled and counted but do not change a scan score. An administrator can review them in `/admin`; set `PHISHGUARD_ADMIN_PASSWORD` in the root `.env` first. Each confirmed report adds 10 points, capped at 100. `GET /dashboard` returns aggregate scan totals and seven-day statistics without URLs or message text.

The `/learn` and `/about` pages contain awareness material and the tool's data-source and limitation notes. QR images are decoded locally in the browser with jsQR; only the decoded URL is sent through the normal scan flow.

Risk levels are based on the backend's current rules:

- **Dangerous:** score of 70 or higher, including a phishing blocklist match.
- **Suspicious:** score from 35 to 69.
- **Safe:** below 35 and the domain appears on the trusted-domain list.
- **Unknown:** below 35, but the domain is not on the trusted-domain list.

The Google Safe Browsing, URLhaus, and OpenPhish entries are placeholders; they make no network requests. The scanner combines its blocklist and URL-pattern score with the classifier's phishing probability, using the higher score and capping the result at 100. A blocklist match remains 100. The classifier only evaluates URL features; it does not open submitted links. Its portable JSON model is under `backend/models/`; the untrusted pickle supplied in the imported folder is not used. Sinhala and Tamil reasons remain review placeholders.

The explanation provider interface currently uses localized templates. `LLMExplainer` is only a stub and does not make calls; setting `PHISHGUARD_LLM_API_KEY` enables its attempt and then falls back to templates until a real provider is implemented. Explanations do not decide risk or score. RAG notes and examples are under `backend/rag/`.

The compact training-feature data is in `backend/data/training_features.csv`; it contains feature values and labels, not submitted URLs. The data was split by host during model evaluation to reduce same-host train/test leakage. The reported test metrics are still internal to this dataset and are not a guarantee of real-world accuracy. Check the original dataset's license and attribution before redistributing its data or derived model.

To prepare a new URL/label CSV and retrain, run from the repository root:

```powershell
python -m backend.prepare_ml_data path\to\urls.csv
python -m backend.train_model
```

## Project structure

```text
backend/
  app.py             Flask API and SQLite-backed scan rules
  explainers.py      Template and future LLM explanation providers
  ml_features.py     URL feature extraction shared by training and scans
  ml_model.py        Safe JSON model loader and prediction
  prepare_ml_data.py Build training features from a URL/label CSV
  train_model.py     Train and export the URL-feature classifier
  data/              Feature-only labeled training data
  models/             Portable JSON classifier parameters
  templates/         Localized backend reason and explanation text
  rules/             Editable message scam-pattern rules
  rag/               Placeholder knowledge notes and examples
  load_data.py       Optional public-list loader
  requirements.txt   Python dependencies
src/
  locales/           react-i18next translation JSON files
  components/        Shared interface components
  hooks/             Browser-persisted settings and scan history
  pages/             Home, message, result, history, dashboard, learn, about, and admin views
  services/api.js    Frontend API client
  App.jsx            Routes and application state
```

## Available scripts

Run these commands from the repository root:

```bash
npm run dev      # Start the Vite development server
npm run build    # Build the frontend for production
npm run preview  # Preview the production build locally
```

Run the 30 synthetic message cases from the repository root with:

```powershell
.\backend\.venv\Scripts\python.exe tests\run_message_cases.py
```

The script treats Suspicious or Dangerous as a positive result, and reports binary accuracy, false positives, and false negatives for the 10 phishing and 10 legitimate cases. The 10 explicitly ambiguous edge cases are reported separately and excluded from binary accuracy. The supplied synthetic dataset is only a smoke test, not a measure of real-world detection accuracy.
