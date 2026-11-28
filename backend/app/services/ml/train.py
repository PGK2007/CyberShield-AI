"""Train the TF-IDF + calibrated logistic regression scam classifier.

Run from anywhere:  python backend/app/services/ml/train.py
Outputs artifacts/model.joblib and artifacts/metrics.json (real held-out test metrics).
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

HERE = Path(__file__).resolve().parent
ART = HERE / "artifacts"
DATASET = HERE.parents[3] / "datasets" / "indian_scams_v1.csv"
LABELS = ["digital_arrest", "phishing_upi_scam", "safe"]


def build_pipeline() -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=5000, lowercase=True, sublinear_tf=True)),
        ("clf", CalibratedClassifierCV(LogisticRegression(max_iter=1000), cv=5, method="sigmoid")),
    ])


def main() -> dict:
    df = pd.read_csv(DATASET)
    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df["label"], test_size=0.2, stratify=df["label"], random_state=42
    )
    pipe = build_pipeline()
    pipe.fit(X_train, y_train)
    pred = pipe.predict(X_test)
    metrics = {
        "accuracy": round(float(accuracy_score(y_test, pred)), 4),
        "precision_macro": round(float(precision_score(y_test, pred, average="macro")), 4),
        "recall_macro": round(float(recall_score(y_test, pred, average="macro")), 4),
        "f1_macro": round(float(f1_score(y_test, pred, average="macro")), 4),
        "confusion_matrix": confusion_matrix(y_test, pred, labels=LABELS).tolist(),
        "labels": LABELS,
        "dataset_size": int(len(df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "model_version": "hybrid-v1.0.0",
        "note": "Held-out 20% stratified split of a curated, template-composed dataset; "
                "expect lower accuracy on real-world messages.",
    }
    ART.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, ART / "model.joblib")
    (ART / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    main()
