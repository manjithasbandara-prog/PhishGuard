import ipaddress
import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from flask import Flask, jsonify, request
from flask_cors import CORS

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = Path(os.environ.get("PHISHGUARD_DB", BASE_DIR / "phishguard.sqlite3"))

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
        r"/scan": {"origins": ["http://localhost:5173", "http://127.0.0.1:5173"]},
        r"/health": {"origins": ["http://localhost:5173", "http://127.0.0.1:5173"]},
    },
)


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
            reasons.append("Exact URL appears on the Phishing.Database blocklist.")
        if domain_match:
            reasons.append("Domain appears on the Phishing.Database blocklist.")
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
            signals.append((35, "The host is a raw IP address rather than a domain name."))
        except ValueError:
            pass

        if parsed.scheme != "https":
            signals.append((10, "The URL uses HTTP instead of HTTPS."))
        if "@" in normalized_url:
            signals.append((30, "The URL contains @, which can obscure its destination host."))
        if any(label.startswith("xn--") for label in domain.split(".")):
            signals.append((25, "The domain contains a punycode label."))

        try:
            ipaddress.ip_address(domain)
            is_ip = True
        except ValueError:
            is_ip = False
        labels = domain.split(".")
        subdomain_count = max(0, len(labels) - 2) if not is_ip else 0
        if subdomain_count > 3:
            signals.append((15, "The domain has more than three subdomains."))

        hyphen_count = domain.count("-")
        if hyphen_count > 2:
            signals.append((10, "The domain contains many hyphens."))

        tld = labels[-1] if labels else ""
        if tld in RISKY_TLDS:
            signals.append((15, f"The domain uses the higher-risk .{tld} ending."))

        domain_labels = set(re.split(r"[-.]", domain))
        for brand, official_domain in BRAND_DOMAINS.items():
            if brand in domain_labels and not (
                domain == official_domain or domain.endswith("." + official_domain)
            ):
                signals.append((30, f"The domain uses the {brand.title()} name outside its official domain."))
                break

        matched_pressure_words = [
            word
            for word in PRESSURE_WORDS
            if re.search(rf"(?<![a-z]){word}(?![a-z])", normalized_url, re.IGNORECASE)
        ]
        if matched_pressure_words:
            signals.append(
                (min(24, 8 * len(matched_pressure_words)),
                 "The URL uses pressure-related wording: " + ", ".join(matched_pressure_words) + ".")
            )
        return {
            "flagged": bool(signals),
            "malicious": False,
            "score": sum(points for points, _ in signals),
            "trusted": False,
            "reasons": [reason for _, reason in signals],
        }


def generate_explanation(risk_level, trusted, blocklisted):
    # Replace these templates with the AI description provider when one is configured.
    if blocklisted:
        return "This URL or its domain appears in the phishing blocklist. Avoid opening it."
    if risk_level == "dangerous":
        return "Several URL warning signs were detected. Avoid opening the link or entering personal information."
    if risk_level == "suspicious":
        return "Some URL warning signs were detected. Verify the destination before continuing."
    if risk_level == "safe":
        return "The domain appears on the trusted-sites list and no strong warning signs were detected. This is not a guarantee of safety."
    if trusted:
        return "The domain appears on the trusted-sites list, but URL warning signs were detected. Verify it before continuing."
    return (
        "This link was not found in the available phishing or trusted-site datasets. "
        "The AI check is not configured, so its safety is unknown; it might be safe or unsafe."
    )


def scan_url(value):
    normalized_url = normalize_url(value)
    domain = _domain_from_url(normalized_url)
    providers = [
        PhishingDatabaseProvider(),
        URLPatternProvider(),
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

    blocklisted = any(result["malicious"] for result in provider_results)
    trusted = any(result["trusted"] for result in provider_results)
    score = 100 if blocklisted else min(100, sum(result["score"] for result in provider_results))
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
    if not reasons and trusted:
        reasons.append("Domain appears on the trusted-sites list.")
    elif not reasons:
        reasons.append("This link was not found in the available phishing or trusted-site datasets.")

    sources = [
        {"name": provider.name, "flagged": result["flagged"]}
        for provider, result in zip(providers, provider_results)
    ]
    return {
        "id": str(uuid.uuid4()),
        "url": normalized_url,
        "riskLevel": risk_level,
        "score": score,
        "explanation": generate_explanation(risk_level, trusted, blocklisted),
        "reasons": reasons,
        "sources": sources,
        "scannedAt": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/scan")
def scan():
    payload = request.get_json(silent=True)
    value = payload.get("url") if isinstance(payload, dict) else None
    try:
        return jsonify(scan_url(value))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
