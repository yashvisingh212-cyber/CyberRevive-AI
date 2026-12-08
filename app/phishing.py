import re
import unicodedata
import warnings
from functools import lru_cache
from pathlib import Path

import joblib
from sklearn.exceptions import InconsistentVersionWarning

WORD_MASK = re.compile(r"\[[A-Z_]+\]|(?:https?://|www\.)\S+|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|\d+", re.I)
RULES = (
    (r"\b(urgent|immediately|within \d+ hours?|final warning)\b", "Urgency or time pressure"),
    (r"\b(password|one.time (?:code|password)|otp|pin|security code)\b", "Mentions passwords or verification codes"),
    (r"\b(verify|validate|confirm|restore)\b.{0,40}\b(account|identity|details|payment)\b", "Requests account or identity verification"),
    (r"\b(suspend(?:ed)?|locked|terminat(?:e|ed)|unusual activity)\b", "Threatens restrictions or reports unusual activity"),
    (r"\b(gift cards?|wire transfer|crypto(?:currency)?|claim your (?:reward|prize))\b", "Mentions an unusual payment or prize"),
    (r"(?:https?://|www\.)", "Contains a web link"),
)


def preprocess(text):
    normalized = unicodedata.normalize("NFKC", text)
    normalized = "".join(character for character in normalized if unicodedata.category(character) != "Cf")
    return " ".join(WORD_MASK.sub(" ", normalized).casefold().split())


@lru_cache(maxsize=2)
def load_model(path, modified):
    # Only load the application-owned artifact produced by the local training script.
    with warnings.catch_warnings():
        warnings.simplefilter("error", InconsistentVersionWarning)
        return joblib.load(path)


def analyze_message(message, model_path):
    signs = [label for pattern, label in RULES if re.search(pattern, message, re.I | re.S)]
    path = Path(model_path)
    try:
        model = load_model(path, path.stat().st_mtime_ns)
        classification = int(model.predict([message])[0]) if preprocess(message) else None
    except (OSError, ValueError, EOFError, ImportError, InconsistentVersionWarning):
        classification = None
    score = None
    risk = "suspicious" if len(signs) >= 2 else "unknown"
    prediction = "Model unavailable or insufficient text"
    if classification is not None:
        probabilities = model.predict_proba([message])[0]
        features = model[:-1].transform([message])
        if features.nnz:
            score = float(max(probabilities))
            prediction = "Phishing-like" if classification else "Legitimate-like"
            if classification:
                risk = "suspicious"
            elif score >= 0.75 and not signs:
                risk = "low-risk"
        else:
            prediction = "No recognized model vocabulary"
    return {
        "risk": risk, "prediction": prediction, "confidence": score,
        "evidence": signs,
        "advice": "Verify requests through a known contact or official app before sharing information, opening links, or paying.",
    }
