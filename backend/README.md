# PhishGuard demo backend

A small Flask and SQLite API for the PhishGuard React demo. It does not open submitted links or call any external scanning service. If lists cannot be downloaded, the built-in demo seeds still allow local scans.

## Run locally

From the project root in PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

In another terminal, start the React app with `npm run dev`. The API listens on `http://localhost:5000`; CORS is enabled for Vite at `localhost:5173` and `127.0.0.1:5173`.

The database is created as `backend/phishguard.sqlite3` on first run. Set `PHISHGUARD_DB` to use a different SQLite file.

## Data lists

The app starts with five made-up `.test` phishing URLs and ten trusted seed domains. These keep the demo usable offline. Until you run the loader, those seeds are the only dataset entries; unlisted links will be reported as Unknown, not declared safe. To download current public lists, run this once from the `backend` folder:

```powershell
python load_data.py
```

The loader uses `requests` to retrieve:

- Phishing.Database active URLs: <https://phish.co.za/latest/phishing-links-ACTIVE.txt>
- Phishing.Database active domains: <https://phish.co.za/latest/phishing-domains-ACTIVE.txt>
- Tranco's latest top-sites archive: <https://tranco-list.eu/top-1m.csv.zip> (the first 100,000 domains are loaded)

Phishing.Database is MIT-licensed. Tranco's list is assembled from third-party rankings; review the attribution and terms of those source lists before redistribution. The loader keeps existing data and offline seeds when a download fails, and prints a warning.

## API

### `GET /health`

Returns `{"status":"ok"}`.

### `POST /scan`

Send JSON containing a URL:

```json
{"url":"example.com"}
```

The URL is normalized (HTTPS is added when no scheme is given; host is lowercased; common tracking parameters, fragments, and trailing path slashes are removed). Only HTTP and HTTPS URLs are accepted. Invalid or empty input returns HTTP 400.

The JSON response has the shape:

```json
{
  "id": "uuid",
  "url": "https://example.com",
  "riskLevel": "safe",
  "score": 0,
  "explanation": "The domain appears on the trusted-sites list and no strong warning signs were detected. This is not a guarantee of safety.",
  "reasons": ["Domain appears on the trusted-sites list."],
  "sources": [
    {"name": "Phishing.Database", "flagged": false},
    {"name": "URL pattern analysis", "flagged": false},
    {"name": "Tranco top 100k", "flagged": false},
    {"name": "Google Safe Browsing (placeholder)", "flagged": false},
    {"name": "URLhaus (placeholder)", "flagged": false},
    {"name": "OpenPhish (placeholder)", "flagged": false}
  ],
  "scannedAt": "2026-12-03T00:00:00+00:00"
}
```

Dangerous starts at 70, suspicious at 35, and Safe is only returned for a trusted-list domain with a score below 35. Other low-scoring domains are Unknown. For an Unknown link, the current explanation says it was not found in the available datasets and that safety cannot be determined. **No AI service is configured or called yet.** The marked explanation extension point can later be replaced with an AI description provider, which could describe the link in plain language but should not guarantee safety. A trusted-list match is not a safety guarantee. The three external-provider entries are placeholders and perform no network requests.

## Demo cases

These are synthetic test inputs, except for `google.com`, which demonstrates the offline trusted-domain seed. Expected scores reflect the built-in demo rules before loading the live lists. Copy and paste these into the app's scan field:

| Sample URL | Expected result | Why |
|---|---:|---|
| `http://secure-update.phishguard-demo.test/login` | Dangerous, 100 | Exact match in the demo phishing URL table |
| `http://secure-update.phishguard-demo.test/other` | Dangerous, 100 | Domain match in the demo phishing domain table |
| `https://paypal-login.example/verify` | Suspicious, 46 | Fake brand name and two pressure-related terms |
| `http://192.0.2.10/login` | Suspicious, 53 | Documentation-only IP address, HTTP, and pressure wording |
| `https://google.com/` | Safe, 0 | Trusted-domain seed |
| `https://unlisted-demo-site.example/` | Unknown, 0 | Not listed as trusted and no strong URL warning signs |

## Notes

This is a proof of concept, not a production phishing verdict. A low score or trusted-domain match cannot establish that a URL is safe. The RAG + explainable-AI integration point is marked in `generate_explanation()` in `app.py`.
