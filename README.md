# PhishGuard

PhishGuard is a web app for checking a URL against phishing indicators and explaining the result. It includes a React interface and a small Flask API backed by SQLite.

> **Important:** PhishGuard is a proof of concept, not a security guarantee. It does not open submitted links or call live reputation services. A URL marked Safe or not found in the available data may still be unsafe. Do not use this demo as the sole basis for security decisions.

## Features

- Scan a URL and view a risk level, score, explanation, and detected warning signs.
- Review previous scans in browser history.
- Use the interface in English, Tamil, or Sinhala, with dark and light themes.
- Run locally with built-in demo data, or optionally refresh the backend's lists.

## Tech stack

- **Frontend:** React, Vite, React Router, Tailwind CSS
- **Backend:** Python, Flask, SQLite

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

{"url":"example.com"}
```

The backend normalizes the URL and returns its risk level, score, explanation, reasons, scan timestamp, and provider statuses. `GET /health` returns `{"status":"ok"}`.

Risk levels are based on the backend's current rules:

- **Dangerous:** score of 70 or higher, including a phishing blocklist match.
- **Suspicious:** score from 35 to 69.
- **Safe:** below 35 and the domain appears on the trusted-domain list.
- **Unknown:** below 35, but the domain is not on the trusted-domain list.

The Google Safe Browsing, URLhaus, and OpenPhish entries are placeholders; they make no network requests. There is no AI service or trained machine-learning model configured. The current checks use the loaded lists and URL-pattern heuristics.

## Project structure

```text
backend/
  app.py             Flask API and SQLite-backed scan rules
  load_data.py       Optional public-list loader
  requirements.txt   Python dependencies
src/
  components/        Shared interface components
  hooks/             Browser-persisted settings and scan history
  pages/             Home, result, and history views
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
