# PhishGuard demo backend

A small Flask and SQLite API for the PhishGuard React demo. It does not open submitted links or call any external scanning service. If lists cannot be downloaded, the built-in demo seeds still allow local scans. URL scores also use the bundled URL-feature classifier.

## Run locally on Windows

You need Python 3.9 or newer, Node.js, and npm. The bundled model is ready to use; you do not need to train it before starting the app.

### 1. Configure the frontend

Open PowerShell in the repository root and create the local environment file once:

```powershell
Copy-Item .env.example .env
```

If `.env` already exists, keep it and do not overwrite it.

To enable community-report review, set a private `PHISHGUARD_ADMIN_PASSWORD` in the root `.env`. Do not commit `.env`.

### 2. Start the backend

Open a PowerShell terminal in the repository root and run these commands in order:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Leave this terminal running. The API listens on `http://localhost:5000`. On first startup, it creates `backend/phishguard.sqlite3` and inserts the offline demo data. The bundled model is `backend/models/phishguard_model.json`; if it is missing, scans return HTTP 503.

### 3. Start the frontend

Open a second PowerShell terminal in the repository root and run:

```powershell
npm install
npm run dev
```

Leave this terminal running too. Open the Vite URL printed in the terminal (usually `http://localhost:5173`). The frontend connects to `http://localhost:5000` by default.

### 4. Check the API (optional)

With the backend running, use a third PowerShell terminal:

```powershell
Invoke-RestMethod -Uri http://localhost:5000/health

$body = @{ url = "https://example.com"; lang = "en" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:5000/scan -ContentType "application/json" -Body $body
```

### 5. Run checks (optional)

Run these from the repository root after installing the dependencies:

```powershell
.\backend\.venv\Scripts\python.exe -m unittest backend.test_app -v
npm run build
.\backend\.venv\Scripts\python.exe tests\run_message_cases.py
```

To start the backend later, open a terminal in the repository root and run:

```powershell
cd backend
.\.venv\Scripts\python.exe app.py
```

## URL-feature model

The model combines the phishing-list and URL-pattern checks with the model's estimated phishing probability. The resulting score is the greater of the model percentage and the URL-pattern score, capped at 100; a phishing blocklist match is always 100. Model reasons report the probability separately. They do not determine the risk score.

The checked-in training input at `backend/data/training_features.csv` contains feature values and labels, not submitted URLs. To prepare it from a CSV with `url` and `label` columns:

```powershell
# Run from the repository root.
python -m backend.prepare_ml_data path\to\urls.csv
python -m backend.train_model
```

Preparation applies the same URL normalization and feature extraction used at scan time, removes normalized duplicates, and skips invalid URLs. Training keeps host groups disjoint between training, validation, and held-out test sets. The reported metrics are specific to the supplied dataset and do not establish production accuracy. The supplied pickle model is not loaded; the scanner reads a locally trained JSON parameter file instead. Review the original dataset's license and attribution before redistributing its data or derived model.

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
{"url":"example.com","lang":"en"}
```

`lang` is optional and accepts `en`, `si`, or `ta` (default: `en`). The URL is normalized (HTTPS is added when no scheme is given; host is lowercased; common tracking parameters, fragments, and trailing path slashes are removed). Only HTTP and HTTPS URLs are accepted. Invalid URLs or language codes return HTTP 400.

The JSON response has the shape:

```json
{
  "id": "uuid",
  "url": "https://example.com",
  "riskLevel": "safe",
  "score": 1,
  "explanation": "The domain appears on the trusted-sites list and no strong warning signs were detected. This is not a guarantee of safety.",
  "reasons": [
    {
      "code": "trusted_domain",
      "params": {},
      "text": "Domain appears on the trusted-sites list."
    },
    {
      "code": "ml_phishing_probability",
      "params": {"percentage": 1},
      "text": "The URL-feature model estimates a 1% phishing probability."
    }
  ],
  "sources": [
    {"name": "Phishing.Database", "flagged": false},
    {"name": "URL pattern analysis", "flagged": false},
    {"name": "PhishGuard URL-feature model", "flagged": false},
    {"name": "Tranco top 100k", "flagged": false},
    {"name": "Google Safe Browsing (placeholder)", "flagged": false},
    {"name": "URLhaus (placeholder)", "flagged": false},
    {"name": "OpenPhish (placeholder)", "flagged": false}
  ],
  "scannedAt": "2026-12-03T00:00:00+00:00"
}
```

Dangerous starts at 70, suspicious at 35, and Safe is only returned for a trusted-list domain with a score below 35. Other low-scoring domains are Unknown. `TemplateExplainer` provides the explanation; the optional `LLMExplainer` is a stub and makes no network calls. A trusted-list match is not a safety guarantee. The three external reputation-provider entries are placeholders and perform no network requests.

### `POST /scan-message`

Send a message and its UI language:

```json
{"text":"Urgent: verify your account at example.test/login","lang":"en"}
```

The route extracts domains and URLs, including those without `http`, and runs each through `scan_url`. It also applies the editable rules in `backend/rules/scam_patterns.json`. Detected patterns include their code, points, explanation, and exact matching phrase offsets (`start` and `end`) in the submitted text. The message result has an overall risk score and per-link results. Sinhala and Tamil rule text remains marked `TODO: native speaker review`. Messages are processed for the request and are not written to SQLite.

### Community reports and admin review

`POST /report` accepts `url`, `category`, and an optional `note`. It stores the normalized URL, category, note, timestamp, and review status; no reporter identity or IP is persisted. The IP address is held in process memory only for rate limiting (five submissions per IP per hour), so the limit resets when the backend restarts. Pending reports affect only the visible community count. Set `PHISHGUARD_ADMIN_PASSWORD` in `.env`, then open `/admin` to review the queue. Admin API calls use a Bearer password header. Each confirmed report adds 10 points to subsequent URL scans, capped at 100; rejected and pending reports do not affect scoring.

### `GET /dashboard`

Returns anonymous total scans, threats found, risk-level counts, top message scam patterns, and daily scan totals for the last seven days. The statistics table stores only scan date, risk level, and pattern codes—never URLs or message text.

### Message scanner evaluation

Run the synthetic 30-case evaluation from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe tests\run_message_cases.py
```

It treats Suspicious or Dangerous as a positive result and reports accuracy, false positives, and false negatives for the ten phishing and ten legitimate examples. The ten suspicious/edge examples are reported separately because they have no definitive binary ground truth. These cases are a smoke test, not a real-world accuracy estimate.

## Demo cases

These are synthetic test inputs, except for `google.com`, which demonstrates the offline trusted-domain seed. Results below reflect the bundled URL model and demo rules. Copy and paste these into the app's scan field:

| Sample URL | Expected result | Why |
|---|---:|---|
| `http://secure-update.phishguard-demo.test/login` | Dangerous, 100 | Exact match in the demo phishing URL table |
| `http://secure-update.phishguard-demo.test/other` | Dangerous, 100 | Domain match in the demo phishing domain table |
| `https://paypal-login.example/verify` | Dangerous, 99 | Model probability and URL warning signs |
| `http://192.0.2.10/login` | Dangerous, 100 | Model probability, IP address, HTTP, and pressure wording |
| `https://google.com/` | Safe, 0 | Trusted-domain seed and low model probability |
| `https://unlisted-demo-site.example/` | Unknown, 1 | Not listed as trusted and low model probability |

## Notes

This is a proof of concept, not a production phishing verdict. A low score or trusted-domain match cannot establish that a URL is safe. The imported training set had invalid URLs and repeated hosts; invalid URLs are skipped during preparation, and model evaluation keeps hosts disjoint across splits. The supplied pickle is not loaded because pickle-based model files can execute code when deserialized. `backend/models/phishguard_model.json` contains the locally trained logistic-regression parameters in a non-executable format.
