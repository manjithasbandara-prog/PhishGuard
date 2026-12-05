import argparse
import csv
import json
import math
from pathlib import Path

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

if __package__:
    from .ml_features import FEATURE_COLUMNS
else:
    from ml_features import FEATURE_COLUMNS

RANDOM_STATE = 42


def load_dataset(path):
    rows = []
    labels = []
    groups = []
    with Path(path).open(newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)
        expected_columns = {*FEATURE_COLUMNS, "label", "host_group"}
        if not expected_columns.issubset(reader.fieldnames or []):
            raise ValueError("Training CSV is missing required feature, label, or host-group columns.")
        for row in reader:
            try:
                values = [float(row[name]) for name in FEATURE_COLUMNS]
                labels.append(int(row["label"]))
                groups.append(row["host_group"])
            except (TypeError, ValueError) as error:
                raise ValueError("Training CSV contains invalid numeric values.") from error
            if not all(math.isfinite(value) for value in values):
                raise ValueError("Training CSV contains non-finite feature values.")
            rows.append(values)

    if not rows or set(labels) != {0, 1}:
        raise ValueError("Training data must contain feature rows for labels 0 and 1.")
    if any(not group for group in groups):
        raise ValueError("Training data must include a host group for every row.")
    return rows, labels, groups


def train_model(dataset_path, model_path):
    features, labels, groups = load_dataset(dataset_path)
    development_indices, test_indices = next(
        GroupShuffleSplit(
            n_splits=1,
            test_size=0.15,
            random_state=RANDOM_STATE,
        ).split(features, labels, groups)
    )
    development_x = [features[index] for index in development_indices]
    development_y = [labels[index] for index in development_indices]
    development_groups = [groups[index] for index in development_indices]
    test_x = [features[index] for index in test_indices]
    test_y = [labels[index] for index in test_indices]

    train_indices, validation_indices = next(
        GroupShuffleSplit(
            n_splits=1,
            test_size=0.1764706,
            random_state=RANDOM_STATE,
        ).split(development_x, development_y, development_groups)
    )
    train_x = [development_x[index] for index in train_indices]
    train_y = [development_y[index] for index in train_indices]
    validation_x = [development_x[index] for index in validation_indices]
    validation_y = [development_y[index] for index in validation_indices]

    if set(test_y) != {0, 1} or set(validation_y) != {0, 1}:
        raise ValueError("The host-grouped dataset split must contain both labels.")

    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(
            max_iter=1000,
            random_state=RANDOM_STATE,
            class_weight="balanced",
        ),
    )
    model.fit(train_x, train_y)
    validation_predictions = model.predict(validation_x)
    validation_f1 = f1_score(validation_y, validation_predictions, zero_division=0)

    model.fit(development_x, development_y)
    test_predictions = model.predict(test_x)
    metrics = {
        "precision": precision_score(test_y, test_predictions, zero_division=0),
        "recall": recall_score(test_y, test_predictions, zero_division=0),
        "f1": f1_score(test_y, test_predictions, zero_division=0),
    }

    model_path = Path(model_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    scaler = model.named_steps["standardscaler"]
    classifier = model.named_steps["logisticregression"]
    artifact = {
        "model_type": "logistic_regression",
        "feature_columns": list(FEATURE_COLUMNS),
        "classes": [int(label) for label in classifier.classes_],
        "threshold": 0.5,
        "scaler": {
            "mean": [float(value) for value in scaler.mean_],
            "scale": [float(value) for value in scaler.scale_],
        },
        "coefficients": [float(value) for value in classifier.coef_[0]],
        "intercept": float(classifier.intercept_[0]),
    }
    with model_path.open("w", encoding="utf-8") as model_file:
        json.dump(artifact, model_file, separators=(",", ":"), allow_nan=False)
    return validation_f1, metrics


def main():
    parser = argparse.ArgumentParser(description="Train the PhishGuard URL-feature model.")
    parser.add_argument(
        "--dataset",
        default=str(Path(__file__).resolve().parent / "data" / "training_features.csv"),
    )
    parser.add_argument(
        "--output",
        default=str(Path(__file__).resolve().parent / "models" / "phishguard_model.json"),
    )
    args = parser.parse_args()
    validation_f1, metrics = train_model(args.dataset, args.output)
    print(f"Validation F1: {validation_f1:.4f}")
    print("Held-out test metrics: " + ", ".join(f"{key}={value:.4f}" for key, value in metrics.items()))
    print(f"Model saved to {args.output}")


if __name__ == "__main__":
    main()
