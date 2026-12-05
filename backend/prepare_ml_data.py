import argparse
import csv
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from .app import normalize_url
    from .ml_features import FEATURE_COLUMNS, extract_features
else:
    from app import normalize_url
    from ml_features import FEATURE_COLUMNS, extract_features


def prepare_dataset(source_path, output_path):
    source_path = Path(source_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    seen_urls = {}
    host_groups = {}
    skipped_urls = 0

    with source_path.open(newline="", encoding="utf-8-sig") as source_file:
        reader = csv.DictReader(source_file)
        if not {"url", "label"}.issubset(reader.fieldnames or []):
            raise ValueError("Source CSV must contain 'url' and 'label' columns.")

        rows = []
        for row in reader:
            try:
                url = normalize_url(row["url"])
            except ValueError:
                skipped_urls += 1
                continue
            try:
                label = int(row["label"])
            except (TypeError, ValueError) as error:
                raise ValueError("Source labels must be integers 0 or 1.") from error
            if label not in {0, 1}:
                raise ValueError("Source labels must be integers 0 or 1.")

            previous_label = seen_urls.get(url)
            if previous_label is not None:
                if previous_label != label:
                    raise ValueError(f"Conflicting labels found for normalized URL: {url}")
                continue
            seen_urls[url] = label
            host = urlsplit(url).hostname or ""
            host_group = host_groups.setdefault(host, len(host_groups))
            rows.append(
                {
                    **extract_features(url),
                    "label": label,
                    "host_group": host_group,
                }
            )

    if not rows or {row["label"] for row in rows} != {0, 1}:
        raise ValueError("Prepared dataset must contain both labels 0 and 1.")

    with output_path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(
            output_file,
            fieldnames=[*FEATURE_COLUMNS, "label", "host_group"],
        )
        writer.writeheader()
        writer.writerows(rows)

    return len(rows), skipped_urls


def main():
    parser = argparse.ArgumentParser(description="Prepare URL features for model training.")
    parser.add_argument("source_csv", help="CSV containing 'url' and 'label' columns")
    parser.add_argument(
        "--output",
        default=str(Path(__file__).resolve().parent / "data" / "training_features.csv"),
    )
    args = parser.parse_args()
    row_count, skipped_urls = prepare_dataset(args.source_csv, args.output)
    print(f"Prepared {row_count} unique URLs; skipped {skipped_urls} invalid URLs.")
    print(f"Training features saved to {args.output}")


if __name__ == "__main__":
    main()
