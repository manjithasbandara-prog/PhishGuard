import ipaddress
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import uuid
from collections import deque
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS

if __package__:
    from .explainers import LLMExplainer, TemplateExplainer, generate_explanation
    from .ml_model import predict_url
    from .rag import retrieve
else:
    from explainers import LLMExplainer, TemplateExplainer, generate_explanation
    from ml_model import predict_url
    from rag import retrieve

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = Path(os.environ.get("PHISHGUARD_DB", BASE_DIR / "phishguard.sqlite3"))
load_dotenv(BASE_DIR.parent / ".env")
load_dotenv(BASE_DIR / ".env")

SUPPORTED_LANGUAGES = {"en", "si", "ta"}
with (BASE_DIR / "templates" / "en.json").open(encoding="utf-8") as template_file:
    REASON_TEMPLATES = {"en": json.load(template_file)}
for _language in ("si", "ta"):
    with (BASE_DIR / "templates" / f"{_language}.json").open(encoding="utf-8") as template_file:
        REASON_TEMPLATES[_language] = json.load(template_file)

SEED_PHISHING_URLS = (
    "http://secure-update.phishguard-demo.test/login",
    "http://verify-account.phishguard-demo.test/portal",
    "http://billing-alert.phishguard-demo.test/session",
    "http://account-unlock.phishguard-demo.test/confirm",
    "http://mailbox-check.phishguard-demo.test/signin",
)
SEED_SAFE_DOMAINS = (
    "google.com",
    "wikipedia.org",
    "github.com",
    "microsoft.com",
    "apple.com",
    "amazon.com",
    "cloudflare.com",
    "mozilla.org",
    "python.org",
    "example.com",
)

TRACKING_PARAMETERS = {
    "fbclid",
    "gclid",
    "dclid",
    "msclkid",
    "mc_cid",
    "mc_eid",
    "igshid",
}
RISKY_TLDS = {"xyz", "top", "tk", "click", "gq", "cf", "ml", "ga"}
PRESSURE_WORDS = ("login", "verify", "unlock")
BRAND_DOMAINS = {
    "amazon": "amazon.com",
    "apple": "apple.com",
    "facebook": "facebook.com",
    "google": "google.com",
    "instagram": "instagram.com",
    "microsoft": "microsoft.com",
    "paypal": "paypal.com",
}

app = Flask(__name__)
CORS(
    app,
    resources={
        r"/.*": {"origins": ["http://localhost:5173", "http://127.0.0.1:5173"]},
    },
)
SCAM_RULES_PATH = BASE_DIR / "rules" / "scam_patterns.json"
MESSAGE_URL_PATTERN = re.compile(
    r"""(?ix)
    (?:https?://|www\.)[^\s<>"']+
    |
    (?<![@\w])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}
    (?::\d{1,5})?(?:[/?#][^\s<>"']*)?
    """
)
REPORT_CATEGORIES = {
    "phishing",
    "impersonation",
    "payment_scam",
    "credential_theft",
    "other",
}
REPORT_WINDOW_SECONDS = 3600
REPORT_LIMIT_PER_WINDOW = 5
_report_attempts = {}
_report_attempts_lock = threading.Lock()


@contextmanager
def _connect():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def normalize_url(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Enter a URL.")
    value = value.strip()
    if len(value) > 2048 or any(character.isspace() or ord(character) < 32 for character in value):
        raise ValueError("Enter a valid URL.")

    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", value):
        value = "https://" + value

    try:
        parsed = urlsplit(value)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
            raise ValueError("Enter a valid HTTP or HTTPS URL.")
        port = parsed.port
    except ValueError as error:
        raise ValueError("Enter a valid HTTP or HTTPS URL.") from error

    host = parsed.hostname.rstrip(".").lower()
    try:
        ip_address = ipaddress.ip_address(host)
        normalized_host = ip_address.compressed
    except ValueError:
        try:
            normalized_host = host.encode("idna").decode("ascii")
        except UnicodeError as error:
            raise ValueError("Enter a valid domain name.") from error
        labels = normalized_host.split(".")
        if (
            len(normalized_host) > 253
            or any(
                not label
                or len(label) > 63
                or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
                for label in labels
            )
        ):
            raise ValueError("Enter a valid domain name.")

    userinfo = parsed.netloc.rsplit("@", 1)[0] + "@" if "@" in parsed.netloc else ""
    host_for_url = f"[{normalized_host}]" if ":" in normalized_host else normalized_host
    netloc = userinfo + host_for_url + (f":{port}" if port is not None else "")
    path = parsed.path.rstrip("/")
    query = [
        (key, item)
        for key, item in parse_qsl(parsed.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in TRACKING_PARAMETERS
    ]
    return urlunsplit((parsed.scheme.lower(), netloc, path, urlencode(query), ""))


def _domain_from_url(normalized_url):
    return urlsplit(normalized_url).hostname.rstrip(".").lower()


def init_db():
    with _connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS phishing_urls (
                url TEXT PRIMARY KEY
            );
            CREATE TABLE IF NOT EXISTS phishing_domains (
                domain TEXT PRIMARY KEY
            );
            CREATE TABLE IF NOT EXISTS safe_domains (
                domain TEXT PRIMARY KEY
            );
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                category TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'confirmed', 'rejected')),
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS reports_url_status_idx
                ON reports(url, status);
            CREATE TABLE IF NOT EXISTS scan_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scanned_on TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                scam_types TEXT NOT NULL DEFAULT '[]'
            );
            CREATE INDEX IF NOT EXISTS scan_stats_day_idx ON scan_stats(scanned_on);
            """
        )
        seed_urls = [(normalize_url(url),) for url in SEED_PHISHING_URLS]
        seed_domains = [(_domain_from_url(url),) for url, in seed_urls]
        connection.executemany("INSERT OR IGNORE INTO phishing_urls(url) VALUES (?)", seed_urls)
        connection.executemany("INSERT OR IGNORE INTO phishing_domains(domain) VALUES (?)", seed_domains)
        connection.executemany(
            "INSERT OR IGNORE INTO safe_domains(domain) VALUES (?)",
            [(domain,) for domain in SEED_SAFE_DOMAINS],
        )


def _load_scam_rules():
    try:
        with SCAM_RULES_PATH.open(encoding="utf-8") as rules_file:
            rules = json.load(rules_file)
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Unable to load scam-pattern rules: {error}") from error
    if not isinstance(rules, list):
        raise RuntimeError("Scam-pattern rules must be a JSON array.")
    return rules


def _extract_message_urls(text):
    extracted = []
    for match in MESSAGE_URL_PATTERN.finditer(text):
        candidate = match.group(0)
        end = match.end()
        while candidate and candidate[-1] in ".,!?;:)]}":
            candidate = candidate[:-1]
            end -= 1
        if candidate:
            extracted.append({"text": candidate, "start": match.start(), "end": end})
    return extracted


def _analyze_message_patterns(text, lang):
    detections = []
    for rule in _load_scam_rules():
        keywords = rule.get("keywords", {}).get(lang, [])
        matched_spans = {}
        for keyword in keywords:
            if not isinstance(keyword, str) or keyword.startswith("TODO:"):
                continue
            pattern = re.compile(r"(?<!\w)" + re.escape(keyword) + r"(?!\w)", re.IGNORECASE)
            for match in pattern.finditer(text):
                matched_spans[(match.start(), match.end())] = {
                    "phrase": match.group(0),
                    "start": match.start(),
                    "end": match.end(),
                }
        if matched_spans:
            detections.append(
                {
                    "code": rule["code"],
                    "name": rule.get("name", {}).get(lang, rule["code"]),
                    "points": int(rule["points"]),
                    "explanation": rule.get("explanation", {}).get(lang, ""),
                    "matches": sorted(matched_spans.values(), key=lambda item: item["start"]),
                }
            )
    return detections


def scan_message(text, lang="en"):
    if not isinstance(lang, str) or lang not in SUPPORTED_LANGUAGES:
        raise ValueError("Language must be one of: en, si, ta.")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Enter a message to scan.")
    if len(text) > 20000:
        raise ValueError("Messages must be 20,000 characters or fewer.")

    links = []
    successful_results = []
    for match in _extract_message_urls(text):
        link = dict(match)
        try:
            result = scan_url(match["text"], lang)
            link["result"] = result
            successful_results.append(result)
        except ValueError as error:
            link["error"] = str(error)
        links.append(link)

    patterns = _analyze_message_patterns(text, lang)
    link_score = max((result["score"] for result in successful_results), default=0)
    pattern_score = sum(pattern["points"] for pattern in patterns)
    score = min(100, link_score + pattern_score)
    if score >= 70:
        risk_level = "dangerous"
    elif score >= 35:
        risk_level = "suspicious"
    elif successful_results and all(result["riskLevel"] == "safe" for result in successful_results) and not patterns:
        risk_level = "safe"
    else:
        risk_level = "unknown"

    pattern_reasons = [
        {
            "code": pattern["code"],
            "params": {"points": pattern["points"]},
            "text": pattern["explanation"],
        }
        for pattern in patterns
    ]
    link_reasons = [
        reason
        for result in successful_results
        for reason in result["reasons"]
    ]
    localized_reasons = pattern_reasons + [
        _localized_reason(reason, lang) for reason in link_reasons
    ]
    if not localized_reasons:
        localized_reasons.append(_localized_reason({"code": "not_listed", "params": {}}, lang))
    reason_codes = [reason["code"] for reason in localized_reasons]
    blocklisted = any(
        reason["code"] in {"blocklist_exact_url", "blocklist_domain"}
        for result in successful_results
        for reason in result["reasons"]
    )
    trusted = bool(successful_results) and all(
        result["riskLevel"] == "safe" for result in successful_results
    )
    context = retrieve(reason_codes, lang)
    api_key = os.environ.get("PHISHGUARD_LLM_API_KEY")
    explanation = generate_explanation(
        risk_level=risk_level,
        trusted=trusted,
        blocklisted=blocklisted,
        reason_codes=reason_codes,
        lang=lang,
        context=context,
        api_key=api_key,
        llm_explainer=LLMExplainer(api_key),
        template_explainer=TemplateExplainer(REASON_TEMPLATES[lang]["explanations"]),
    )
    return {
        "id": str(uuid.uuid4()),
        "kind": "message",
        "text": text,
        "riskLevel": risk_level,
        "score": score,
        "explanation": explanation,
        "reasons": localized_reasons,
        "patterns": patterns,
        "links": links,
        "scannedAt": datetime.now(timezone.utc).isoformat(),
    }


def _record_scan_stats(risk_level, scam_types=None):
    with _connect() as connection:
        connection.execute(
            "INSERT INTO scan_stats(scanned_on, risk_level, scam_types) VALUES (?, ?, ?)",
            (
                datetime.now(timezone.utc).date().isoformat(),
                risk_level,
                json.dumps(sorted(set(scam_types or []))),
            ),
        )


class ScanProvider:
    name = "Scan provider"

    def check(self, connection, normalized_url, domain):
        raise NotImplementedError


class PhishingDatabaseProvider(ScanProvider):
    name = "Phishing.Database"

    def check(self, connection, normalized_url, domain):
        exact_match = connection.execute(
            "SELECT 1 FROM phishing_urls WHERE url = ?", (normalized_url,)
        ).fetchone() is not None
        domain_match = _domain_is_listed(connection, "phishing_domains", domain)
        flagged = exact_match or domain_match
        reasons = []
        if exact_match:
            reasons.append({"code": "blocklist_exact_url", "params": {}})
        if domain_match:
            reasons.append({"code": "blocklist_domain", "params": {}})
        return {
            "flagged": flagged,
            "malicious": flagged,
            "score": 100 if flagged else 0,
            "trusted": False,
            "reasons": reasons,
        }


class TrustedDomainsProvider(ScanProvider):
    name = "Tranco top 100k"

    def check(self, connection, normalized_url, domain):
        return {
            "flagged": False,
            "malicious": False,
            "score": 0,
            "trusted": _domain_is_listed(connection, "safe_domains", domain),
            "reasons": [],
        }


class PlaceholderProvider(ScanProvider):
    def __init__(self, name):
        self.name = name

    def check(self, connection, normalized_url, domain):
        # Extension point: integrate a real provider here when one is configured.
        return {
            "flagged": False,
            "malicious": False,
            "score": 0,
            "trusted": False,
            "reasons": [],
        }


def _domain_is_listed(connection, table, domain):
    labels = domain.lower().split(".")
    for index in range(len(labels)):
        candidate = ".".join(labels[index:])
        if connection.execute(
            f"SELECT 1 FROM {table} WHERE domain = ?", (candidate,)
        ).fetchone():
            return True
    return False


class URLPatternProvider(ScanProvider):
    name = "URL pattern analysis"

    def check(self, connection, normalized_url, domain):
        parsed = urlsplit(normalized_url)
        signals = []
        try:
            ipaddress.ip_address(domain)
            signals.append((35, {"code": "ip_address", "params": {}}))
        except ValueError:
            pass

        if parsed.scheme != "https":
            signals.append((10, {"code": "insecure_protocol", "params": {}}))
        if "@" in normalized_url:
            signals.append((30, {"code": "at_symbol", "params": {}}))
        if any(label.startswith("xn--") for label in domain.split(".")):
            signals.append((25, {"code": "punycode_domain", "params": {}}))

        try:
            ipaddress.ip_address(domain)
            is_ip = True
        except ValueError:
            is_ip = False
        labels = domain.split(".")
        subdomain_count = max(0, len(labels) - 2) if not is_ip else 0
        if subdomain_count > 3:
            signals.append((15, {"code": "many_subdomains", "params": {"count": subdomain_count}}))

        hyphen_count = domain.count("-")
        if hyphen_count > 2:
            signals.append((10, {"code": "many_hyphens", "params": {"count": hyphen_count}}))

        tld = labels[-1] if labels else ""
        if tld in RISKY_TLDS:
            signals.append((15, {"code": "risky_tld", "params": {"tld": tld}}))

        domain_labels = set(re.split(r"[-.]", domain))
        for brand, official_domain in BRAND_DOMAINS.items():
            if brand in domain_labels and not (
                domain == official_domain or domain.endswith("." + official_domain)
            ):
                signals.append((30, {"code": "brand_mismatch", "params": {"brand": brand}}))
                break

        matched_pressure_words = [
            word
            for word in PRESSURE_WORDS
            if re.search(rf"(?<![a-z]){word}(?![a-z])", normalized_url, re.IGNORECASE)
        ]
        if matched_pressure_words:
            signals.append(
                (
                    min(24, 8 * len(matched_pressure_words)),
                    {"code": "pressure_words", "params": {"words": ", ".join(matched_pressure_words)}},
                )
            )
        return {
            "flagged": bool(signals),
            "malicious": False,
            "score": sum(points for points, _ in signals),
            "trusted": False,
            "reasons": [reason for _, reason in signals],
        }


class URLModelProvider(ScanProvider):
    name = "PhishGuard URL-feature model"

    def check(self, connection, normalized_url, domain):
        prediction = predict_url(normalized_url)
        percentage = int(prediction["phishing_probability"] * 100 + 0.5)
        return {
            "flagged": percentage >= 35,
            "malicious": False,
            "score": percentage,
            "trusted": False,
            "reasons": [
                {
                    "code": "ml_phishing_probability",
                    "params": {"percentage": percentage},
                }
            ],
        }


def _localized_reason(reason, lang):
    params = reason["params"]
    text = REASON_TEMPLATES[lang]["reasons"][reason["code"]].format(**params)
    return {"code": reason["code"], "params": params, "text": text}


def validate_language(text, lang):
    if not isinstance(text, str) or not isinstance(lang, str) or lang not in SUPPORTED_LANGUAGES:
        return False
    letters = [character for character in text if character.isalpha()]
    if not letters:
        return False
    if lang == "si":
        matching = sum("\u0d80" <= character <= "\u0dff" for character in letters)
    elif lang == "ta":
        matching = sum("\u0b80" <= character <= "\u0bff" for character in letters)
    else:
        matching = sum("a" <= character.lower() <= "z" for character in letters)
    return matching / len(letters) > 0.5


def scan_url(url, lang="en"):
    if not isinstance(lang, str) or lang not in SUPPORTED_LANGUAGES:
        raise ValueError("Language must be one of: en, si, ta.")
    normalized_url = normalize_url(url)
    domain = _domain_from_url(normalized_url)
    providers = [
        PhishingDatabaseProvider(),
        URLPatternProvider(),
        URLModelProvider(),
        TrustedDomainsProvider(),
        PlaceholderProvider("Google Safe Browsing (placeholder)"),
        PlaceholderProvider("URLhaus (placeholder)"),
        PlaceholderProvider("OpenPhish (placeholder)"),
    ]

    with _connect() as connection:
        provider_results = [
            provider.check(connection, normalized_url, domain)
            for provider in providers
        ]
        report_counts = connection.execute(
            """
            SELECT
                COUNT(*) AS community_count,
                COALESCE(SUM(CASE WHEN status = 'confirmed' THEN 1 ELSE 0 END), 0) AS confirmed_count
            FROM reports
            WHERE url = ? AND status != 'rejected'
            """,
            (normalized_url,),
        ).fetchone()

    blocklisted = any(result["malicious"] for result in provider_results)
    trusted = any(result["trusted"] for result in provider_results)
    base_score = 100 if blocklisted else min(
        100,
        max(result["score"] for result in provider_results),
    )
    confirmed_count = report_counts["confirmed_count"]
    score = min(100, base_score + confirmed_count * 10)
    if score >= 70:
        risk_level = "dangerous"
    elif score >= 35:
        risk_level = "suspicious"
    elif trusted:
        risk_level = "safe"
    else:
        risk_level = "unknown"

    reasons = [
        reason
        for result in provider_results
        for reason in result["reasons"]
    ]
    if confirmed_count:
        reasons.append(
            {
                "code": "confirmed_community_reports",
                "params": {"count": confirmed_count, "points": confirmed_count * 10},
            }
        )
    if not reasons and trusted:
        reasons.append({"code": "trusted_domain", "params": {}})
    elif not reasons:
        reasons.append({"code": "not_listed", "params": {}})

    localized_reasons = [_localized_reason(reason, lang) for reason in reasons]
    explanation_context = retrieve([reason["code"] for reason in reasons], lang)
    api_key = os.environ.get("PHISHGUARD_LLM_API_KEY")
    explanation = generate_explanation(
        risk_level=risk_level,
        trusted=trusted,
        blocklisted=blocklisted,
        reason_codes=[reason["code"] for reason in reasons],
        lang=lang,
        context=explanation_context,
        api_key=api_key,
        llm_explainer=LLMExplainer(api_key),
        template_explainer=TemplateExplainer(REASON_TEMPLATES[lang]["explanations"]),
    )
    sources = [
        {"name": provider.name, "flagged": result["flagged"]}
        for provider, result in zip(providers, provider_results)
    ]
    return {
        "id": str(uuid.uuid4()),
        "url": normalized_url,
        "riskLevel": risk_level,
        "score": score,
        "explanation": explanation,
        "reasons": localized_reasons,
        "sources": sources,
        "communityReports": {
            "label": "community-reported" if report_counts["community_count"] else None,
            "count": report_counts["community_count"],
            "confirmedCount": confirmed_count,
        },
        "scannedAt": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/scan")
def scan():
    payload = request.get_json(silent=True)
    value = payload.get("url") if isinstance(payload, dict) else None
    lang = payload.get("lang", "en") if isinstance(payload, dict) else "en"
    try:
        result = scan_url(value, lang)
        _record_scan_stats(result["riskLevel"])
        return jsonify(result)
    except FileNotFoundError as error:
        return jsonify({"error": str(error)}), 503
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@app.post("/scan-message")
def scan_message_route():
    payload = request.get_json(silent=True)
    text = payload.get("text") if isinstance(payload, dict) else None
    lang = payload.get("lang", "en") if isinstance(payload, dict) else "en"
    try:
        result = scan_message(text, lang)
        _record_scan_stats(
            result["riskLevel"],
            [pattern["code"] for pattern in result["patterns"]],
        )
        return jsonify(result)
    except FileNotFoundError as error:
        return jsonify({"error": str(error)}), 503
    except RuntimeError as error:
        return jsonify({"error": str(error)}), 503
    except (ValueError, json.JSONDecodeError) as error:
        return jsonify({"error": str(error)}), 400


def _report_count(connection, normalized_url):
    row = connection.execute(
        "SELECT COUNT(*) AS count FROM reports WHERE url = ? AND status != 'rejected'",
        (normalized_url,),
    ).fetchone()
    return row["count"]


def _rate_limit_report(ip_address):
    now = time.monotonic()
    with _report_attempts_lock:
        attempts = _report_attempts.setdefault(ip_address, deque())
        while attempts and now - attempts[0] >= REPORT_WINDOW_SECONDS:
            attempts.popleft()
        if len(attempts) >= REPORT_LIMIT_PER_WINDOW:
            return False
        attempts.append(now)
        return True


@app.post("/report")
def report():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "A JSON request body is required."}), 400
    category = payload.get("category")
    note = payload.get("note", "")
    try:
        normalized_url = normalize_url(payload.get("url"))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    if not isinstance(category, str) or category not in REPORT_CATEGORIES:
        return jsonify({"error": "Choose a valid report category."}), 400
    if not isinstance(note, str) or len(note) > 1000:
        return jsonify({"error": "Report notes must be 1,000 characters or fewer."}), 400
    if not _rate_limit_report(request.remote_addr or "unknown"):
        return jsonify({"error": "Too many reports. Try again later."}), 429

    with _connect() as connection:
        connection.execute(
            "INSERT INTO reports(url, category, note, created_at) VALUES (?, ?, ?, ?)",
            (normalized_url, category, note.strip(), datetime.now(timezone.utc).isoformat()),
        )
        count = _report_count(connection, normalized_url)
    return jsonify({"status": "community-reported", "count": count}), 201


def _authorized_admin():
    configured_password = os.environ.get("PHISHGUARD_ADMIN_PASSWORD", "")
    if not configured_password:
        return None, (jsonify({"error": "Admin password is not configured."}), 503)
    authorization = request.headers.get("Authorization", "")
    provided_password = authorization[7:] if authorization.startswith("Bearer ") else ""
    if not secrets.compare_digest(provided_password, configured_password):
        return None, (jsonify({"error": "Admin authentication failed."}), 401)
    return True, None


@app.get("/admin/reports")
def admin_reports():
    authorized, error_response = _authorized_admin()
    if not authorized:
        return error_response
    status = request.args.get("status", "pending")
    if status not in {"pending", "confirmed", "rejected", "all"}:
        return jsonify({"error": "Choose a valid report status."}), 400
    with _connect() as connection:
        if status == "all":
            rows = connection.execute("SELECT * FROM reports ORDER BY created_at DESC").fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM reports WHERE status = ? ORDER BY created_at DESC",
                (status,),
            ).fetchall()
    return jsonify(
        [
            {
                "id": row["id"],
                "url": row["url"],
                "category": row["category"],
                "note": row["note"],
                "status": row["status"],
                "createdAt": row["created_at"],
            }
            for row in rows
        ]
    )


@app.patch("/admin/reports/<int:report_id>")
def review_report(report_id):
    authorized, error_response = _authorized_admin()
    if not authorized:
        return error_response
    payload = request.get_json(silent=True)
    status = payload.get("status") if isinstance(payload, dict) else None
    if status not in {"confirmed", "rejected"}:
        return jsonify({"error": "Report status must be confirmed or rejected."}), 400
    with _connect() as connection:
        cursor = connection.execute(
            "UPDATE reports SET status = ? WHERE id = ?",
            (status, report_id),
        )
        if cursor.rowcount == 0:
            return jsonify({"error": "Report not found."}), 404
    return jsonify({"id": report_id, "status": status})


@app.get("/dashboard")
def dashboard():
    lang = request.args.get("lang", "en")
    if lang not in SUPPORTED_LANGUAGES:
        return jsonify({"error": "Language must be one of: en, si, ta."}), 400
    today = datetime.now(timezone.utc).date()
    start_day = today - timedelta(days=6)
    with _connect() as connection:
        total_scans = connection.execute("SELECT COUNT(*) AS count FROM scan_stats").fetchone()["count"]
        threats_found = connection.execute(
            "SELECT COUNT(*) AS count FROM scan_stats WHERE risk_level IN ('suspicious', 'dangerous')"
        ).fetchone()["count"]
        risk_rows = connection.execute(
            "SELECT risk_level, COUNT(*) AS count FROM scan_stats GROUP BY risk_level"
        ).fetchall()
        daily_rows = connection.execute(
            """
            SELECT scanned_on, COUNT(*) AS count
            FROM scan_stats
            WHERE scanned_on >= ? AND scanned_on <= ?
            GROUP BY scanned_on
            """,
            (start_day.isoformat(), today.isoformat()),
        ).fetchall()
        recent_rows = connection.execute(
            "SELECT scam_types FROM scan_stats WHERE scanned_on >= ?",
            (start_day.isoformat(),),
        ).fetchall()

    risk_breakdown = {level: 0 for level in ("safe", "suspicious", "dangerous", "unknown")}
    risk_breakdown.update({row["risk_level"]: row["count"] for row in risk_rows})
    daily_counts = {row["scanned_on"]: row["count"] for row in daily_rows}
    scans_per_day = [
        {
            "date": (start_day + timedelta(days=offset)).isoformat(),
            "count": daily_counts.get((start_day + timedelta(days=offset)).isoformat(), 0),
        }
        for offset in range(7)
    ]
    pattern_counts = {}
    for row in recent_rows:
        for code in json.loads(row["scam_types"]):
            pattern_counts[code] = pattern_counts.get(code, 0) + 1
    try:
        rule_names = {
            rule["code"]: rule.get("name", {}).get(lang, rule["code"])
            for rule in _load_scam_rules()
        }
    except RuntimeError as error:
        return jsonify({"error": str(error)}), 503
    top_scam_types = [
        {"code": code, "name": rule_names.get(code, code), "count": count}
        for code, count in sorted(pattern_counts.items(), key=lambda item: (-item[1], item[0]))[:5]
    ]
    scam_of_week = top_scam_types[0] if top_scam_types else None
    return jsonify(
        {
            "totalScans": total_scans,
            "threatsFound": threats_found,
            "riskBreakdown": risk_breakdown,
            "topScamTypes": top_scam_types,
            "scansPerDay": scans_per_day,
            "scamOfWeek": scam_of_week,
        }
    )


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
