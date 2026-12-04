import csv
import io
import zipfile

import requests

from app import (
    _domain_from_url,
    _connect,
    init_db,
    normalize_url,
    SEED_PHISHING_URLS,
    SEED_SAFE_DOMAINS,
)

PHISHING_URLS_SOURCE = "https://phish.co.za/latest/phishing-links-ACTIVE.txt"
PHISHING_DOMAINS_SOURCE = "https://phish.co.za/latest/phishing-domains-ACTIVE.txt"
TRANCO_SOURCE = "https://tranco-list.eu/top-1m.csv.zip"
DOWNLOAD_TIMEOUT_SECONDS = 30
BATCH_SIZE = 1000


def _download_text(url):
    response = requests.get(url, timeout=DOWNLOAD_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.text.splitlines()


def _download_bytes(url):
    response = requests.get(url, timeout=DOWNLOAD_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.content


def _load_phishing_urls(connection, lines):
    values = set()
    for line in lines:
        candidate = line.strip()
        if not candidate or candidate.startswith("#"):
            continue
        try:
            values.add(normalize_url(candidate))
        except ValueError:
            continue
    if not values:
        raise ValueError("The downloaded phishing URL list contained no valid entries.")
    values.update(normalize_url(url) for url in SEED_PHISHING_URLS)
    connection.execute("DELETE FROM phishing_urls")
    connection.executemany(
        "INSERT OR IGNORE INTO phishing_urls(url) VALUES (?)",
        [(value,) for value in values],
    )
    return len(values)


def _clean_domain(line):
    candidate = line.strip().lower()
    if not candidate or candidate.startswith("#"):
        return None
    parts = candidate.split()
    candidate = parts[-1].strip().rstrip(".")
    if "://" in candidate:
        try:
            candidate = _domain_from_url(normalize_url(candidate))
        except ValueError:
            return None
    else:
        candidate = candidate.split("/", 1)[0].split(":", 1)[0]
    try:
        normalized = candidate.encode("idna").decode("ascii")
    except UnicodeError:
        return None
    if not normalized or any(
        not label
        or len(label) > 63
        or not label[0].isalnum()
        or not label[-1].isalnum()
        or not all(character.isalnum() or character == "-" for character in label)
        for label in normalized.split(".")
    ):
        return None
    return normalized


def _load_domains(connection, table, domains):
    unique_domains = {_clean_domain(domain) for domain in domains}
    unique_domains.discard(None)
    if not unique_domains:
        raise ValueError(f"The downloaded {table} list contained no valid entries.")
    if table == "phishing_domains":
        unique_domains.update(_domain_from_url(url) for url in SEED_PHISHING_URLS)
    elif table == "safe_domains":
        unique_domains.update(SEED_SAFE_DOMAINS)
    else:
        raise ValueError(f"Unsupported domain table: {table}")
    connection.execute(f"DELETE FROM {table}")
    connection.executemany(
        f"INSERT OR IGNORE INTO {table}(domain) VALUES (?)",
        [(domain,) for domain in unique_domains],
    )
    return len(unique_domains)


def _load_tranco(connection, content):
    domains = []
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        csv_name = next((name for name in archive.namelist() if name.lower().endswith(".csv")), None)
        if csv_name is None:
            raise ValueError("Tranco archive did not contain a CSV file.")
        with archive.open(csv_name) as csv_file:
            reader = csv.reader(io.TextIOWrapper(csv_file, encoding="utf-8"))
            for row in reader:
                if len(row) >= 2:
                    domains.append(row[1])
                    if len(domains) == 100_000:
                        break
    return _load_domains(connection, "safe_domains", domains)


def _refresh(source_name, load_function):
    try:
        return load_function()
    except (requests.RequestException, OSError, ValueError, zipfile.BadZipFile) as error:
        print(f"Could not load {source_name}; existing data and offline seeds were kept: {error}")
        return None


def load_data():
    init_db()
    with _connect() as connection:
        url_count = _refresh(
            "Phishing.Database URL list",
            lambda: _load_phishing_urls(connection, _download_text(PHISHING_URLS_SOURCE)),
        )
        domain_count = _refresh(
            "Phishing.Database domain list",
            lambda: _load_domains(
                connection,
                "phishing_domains",
                _download_text(PHISHING_DOMAINS_SOURCE),
            ),
        )
        tranco_count = _refresh(
            "Tranco top-sites list",
            lambda: _load_tranco(
                connection,
                _download_bytes(TRANCO_SOURCE),
            ),
        )
    for name, count in (
        ("phishing URLs", url_count),
        ("phishing domains", domain_count),
        ("trusted domains", tranco_count),
    ):
        if count is not None:
            print(f"Loaded {count:,} {name}.")


if __name__ == "__main__":
    load_data()
