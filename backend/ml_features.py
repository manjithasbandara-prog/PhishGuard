import ipaddress
from urllib.parse import urlsplit


FEATURE_COLUMNS = (
    "url_length",
    "dot_count",
    "hyphen_count",
    "subdomain_count",
    "has_https",
    "has_ip",
    "suspicious_keyword_count",
)
SUSPICIOUS_KEYWORDS = ("login", "verify", "account", "secure", "update")


def extract_features(url):
    parsed = urlsplit(url)
    hostname = parsed.hostname or ""
    try:
        ipaddress.ip_address(hostname)
        has_ip = 1
    except ValueError:
        has_ip = 0

    subdomain_count = (
        0 if has_ip or not hostname else max(0, len(hostname.split(".")) - 2)
    )
    return {
        "url_length": len(url),
        "dot_count": url.count("."),
        "hyphen_count": url.count("-"),
        "subdomain_count": subdomain_count,
        "has_https": int(parsed.scheme.lower() == "https"),
        "has_ip": has_ip,
        "suspicious_keyword_count": sum(
            keyword in url.lower() for keyword in SUSPICIOUS_KEYWORDS
        ),
    }
