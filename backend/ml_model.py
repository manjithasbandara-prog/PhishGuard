import json
import math
from functools import lru_cache
from pathlib import Path

if __package__:
    from .ml_features import FEATURE_COLUMNS, extract_features
else:
    from ml_features import FEATURE_COLUMNS, extract_features

MODEL_PATH = Path(__file__).resolve().parent / "models" / "phishguard_model.json"


@lru_cache(maxsize=1)
def _load_model():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Trained model not found at {MODEL_PATH}. Run train_model.py first."
        )

    try:
        with MODEL_PATH.open(encoding="utf-8") as model_file:
            artifact = json.load(model_file)
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError("The trained model artifact could not be read.") from error
    if not isinstance(artifact, dict):
        raise RuntimeError("The trained model artifact has an invalid format.")

    feature_columns = artifact.get("feature_columns")
    if list(feature_columns or []) != list(FEATURE_COLUMNS):
        raise RuntimeError("The trained model feature schema does not match the scanner.")

    threshold = artifact.get("threshold")
    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or not math.isfinite(threshold)
        or not 0 <= threshold <= 1
    ):
        raise RuntimeError("The trained model threshold is invalid.")

    if artifact.get("model_type") != "logistic_regression" or artifact.get("classes") != [0, 1]:
        raise RuntimeError("The trained model does not contain the expected phishing classifier.")

    scaler = artifact.get("scaler")
    if not isinstance(scaler, dict):
        raise RuntimeError("The trained model scaling parameters are invalid.")
    mean = scaler.get("mean")
    scale = scaler.get("scale")
    coefficients = artifact.get("coefficients")
    intercept = artifact.get("intercept")
    if (
        not isinstance(mean, list)
        or not isinstance(scale, list)
        or not isinstance(coefficients, list)
        or len(mean) != len(FEATURE_COLUMNS)
        or len(scale) != len(FEATURE_COLUMNS)
        or len(coefficients) != len(FEATURE_COLUMNS)
        or not all(isinstance(value, (int, float)) and math.isfinite(value) for value in mean + scale + coefficients)
        or any(value <= 0 for value in scale)
        or isinstance(intercept, bool)
        or not isinstance(intercept, (int, float))
        or not math.isfinite(intercept)
    ):
        raise RuntimeError("The trained model parameters are invalid.")
    return artifact


def predict_url(url):
    features = extract_features(url)
    artifact = _load_model()
    values = [features[name] for name in FEATURE_COLUMNS]
    standardized = [
        (value - mean) / scale
        for value, mean, scale in zip(values, artifact["scaler"]["mean"], artifact["scaler"]["scale"])
    ]
    log_odds = artifact["intercept"] + sum(
        coefficient * value
        for coefficient, value in zip(artifact["coefficients"], standardized)
    )
    if log_odds >= 0:
        phishing_probability = 1 / (1 + math.exp(-log_odds))
    else:
        exp_log_odds = math.exp(log_odds)
        phishing_probability = exp_log_odds / (1 + exp_log_odds)
    if not math.isfinite(phishing_probability) or not 0 <= phishing_probability <= 1:
        raise RuntimeError("The trained model returned an invalid probability.")

    return {
        "prediction": "Phishing" if phishing_probability >= artifact["threshold"] else "Legitimate",
        "phishing_probability": phishing_probability,
        "legitimate_probability": 1 - phishing_probability,
    }
