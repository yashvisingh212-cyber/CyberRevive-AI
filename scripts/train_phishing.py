"""Train the local classifier from the verified MeAJOR CSV release."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import joblib
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.pipeline import make_pipeline

from app.phishing import preprocess

SOURCE_MD5 = "aa8f59e96787cbd696c0b650e5400dc9"
MAX_LENGTH = 12000


def read_rows(path):
    with path.open("rb") as stream:
        checksum = hashlib.file_digest(stream, lambda: hashlib.md5(usedforsecurity=False)).hexdigest()
    if checksum != SOURCE_MD5:
        raise SystemExit("Dataset checksum mismatch. Download the original CSV from Zenodo record 18471483.")

    csv.field_size_limit(20 * 1024 * 1024)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            message = (row["subject"] + " " + row["body"])[:MAX_LENGTH]
            cleaned = preprocess(message)
            if cleaned and row["label"] in {"0", "1", "0.0", "1.0"}:
                source = row["source"].strip()
                fingerprint = hashlib.sha256(cleaned.encode()).digest()
                yield source, int(float(row["label"])), fingerprint, message


def train(dataset, output):
    rows = list(read_rows(dataset))
    source_labels = {}
    for source, label, _, _ in rows:
        source_labels.setdefault(source, Counter())[label] += 1
    candidates = [source for source, labels in source_labels.items() if min(labels[0], labels[1]) >= 100]
    if not candidates:
        raise SystemExit("No source with enough examples of both labels for corpus holdout.")
    # Choose by label coverage and size before training, never by test performance.
    holdout = min(candidates, key=lambda source: (sum(source_labels[source].values()), source))
    label_sets = {}
    for _, label, fingerprint, _ in rows:
        label_sets.setdefault(fingerprint, set()).add(label)

    test, training = {}, {}
    for source, label, fingerprint, message in rows:
        if len(label_sets[fingerprint]) == 1:
            split = test if source == holdout else training
            split.setdefault(fingerprint, (message, label))
    duplicates = training.keys() & test.keys()
    for fingerprint in duplicates:
        del training[fingerprint]
    assert not (training.keys() & test.keys())
    x_train, y_train = zip(*training.values())
    x_test, y_test = zip(*test.values())
    if set(y_train) != {0, 1} or set(y_test) != {0, 1}:
        raise SystemExit("Both splits require both classes after de-duplication.")

    model = make_pipeline(
        TfidfVectorizer(preprocessor=preprocess, ngram_range=(1, 2), min_df=3,
                        max_features=80000, sublinear_tf=True),
        LogisticRegression(solver="liblinear", max_iter=300, random_state=42),
    )
    model.fit(x_train, y_train)
    predicted = model.predict(x_test)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, predicted, average="binary", zero_division=0,
    )
    results = {
        "dataset": "https://doi.org/10.5281/zenodo.18471483",
        "dataset_md5": SOURCE_MD5,
        "sklearn_version": sklearn.__version__,
        "holdout_source": holdout,
        "train_count": len(y_train),
        "test_count": len(y_test),
        "removed_cross_split_duplicates": len(duplicates),
        "accuracy": accuracy_score(y_test, predicted),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "confusion_matrix_labels": ["benign", "phishing"],
        "confusion_matrix": confusion_matrix(y_test, predicted, labels=[0, 1]).tolist(),
    }
    output.mkdir(parents=True, exist_ok=True)
    temporary = output / "phishing.joblib.tmp"
    joblib.dump(model, temporary, compress=3)
    temporary.replace(output / "phishing.joblib")
    evaluation = json.dumps(results, indent=2)
    (output / "phishing_metrics.json").write_text(evaluation + "\n", encoding="utf-8")
    print(evaluation)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    arguments = parser.parse_args()
    train(arguments.dataset, Path(__file__).resolve().parents[1] / "instance")
