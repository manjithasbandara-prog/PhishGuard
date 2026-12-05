import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import app as backend_app
from backend.app import init_db, scan_message


CASES_PATH = Path(__file__).with_name("test_cases.json")


def main():
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    if len(cases) != 30:
        raise ValueError(f"Expected 30 message cases, found {len(cases)}.")
    categories = Counter(case["category"] for case in cases)
    if categories != Counter({"phishing": 10, "legitimate": 10, "suspicious_edge": 10}):
        raise ValueError(f"Expected ten examples per category, found {dict(categories)}.")

    definitive = [case for case in cases if case["expected_phishing"] is not None]
    true_positive = 0
    false_positive = 0
    false_negative = 0
    true_negative = 0
    edge_flagged = 0
    edge_flagged_cases = []
    errors = []

    with tempfile.TemporaryDirectory() as directory:
        backend_app.DATABASE_PATH = Path(directory) / "message-evaluation.sqlite3"
        init_db()
        for case in cases:
            result = scan_message(case["text"], "en")
            if not result["links"] or any(
                not link.get("result")
                or not urlsplit(link["result"]["url"]).hostname.endswith(".test")
                for link in result["links"]
            ):
                raise ValueError(f"{case['id']} must use at least one valid made-up .test link.")
            predicted_phishing = result["riskLevel"] in {"suspicious", "dangerous"}
            expected = case["expected_phishing"]
            if expected is None:
                if predicted_phishing:
                    edge_flagged += 1
                    edge_flagged_cases.append(case["id"])
                continue
            if expected and predicted_phishing:
                true_positive += 1
            elif expected and not predicted_phishing:
                false_negative += 1
                errors.append((case["id"], "false negative", result["riskLevel"]))
            elif not expected and predicted_phishing:
                false_positive += 1
                errors.append((case["id"], "false positive", result["riskLevel"]))
            else:
                true_negative += 1

    accuracy = (true_positive + true_negative) / len(definitive) if definitive else 0
    print(f"Cases: {len(cases)} total ({len(definitive)} labeled, 10 edge cases excluded from binary accuracy)")
    print(f"Accuracy: {accuracy:.1%} ({true_positive + true_negative}/{len(definitive)})")
    print(f"False positives: {false_positive}")
    print(f"False negatives: {false_negative}")
    print(f"Suspicious/edge cases flagged: {edge_flagged}/10")
    if edge_flagged_cases:
        print(f"Flagged edge cases: {', '.join(edge_flagged_cases)}")
    if errors:
        print("Misclassified definitive cases:")
        for case_id, error_type, risk_level in errors:
            print(f"- {case_id}: {error_type} (risk={risk_level})")


if __name__ == "__main__":
    main()
