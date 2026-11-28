"""Inference wrapper: class probabilities + top contributing TF-IDF n-grams."""
from __future__ import annotations

import json
import threading
from pathlib import Path

import joblib
import numpy as np

ART = Path(__file__).resolve().parent / "artifacts"
_lock = threading.Lock()
_pipe = None


def _load():
    global _pipe
    if _pipe is None:
        with _lock:
            if _pipe is None:
                model_path = ART / "model.joblib"
                if not model_path.exists():
                    raise FileNotFoundError(
                        f"{model_path} missing. Run: python datasets/build_dataset.py && "
                        "python backend/app/services/ml/train.py"
                    )
                _pipe = joblib.load(model_path)
    return _pipe


def load_metrics() -> dict:
    path = ART / "metrics.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _mean_coef(clf) -> np.ndarray:
    """Average coefficient matrix across calibration folds (classes x features)."""
    coefs = [c.estimator.coef_ for c in clf.calibrated_classifiers_]
    return np.mean(coefs, axis=0)


def predict(text: str, top_k: int = 5) -> dict:
    pipe = _load()
    tfidf, clf = pipe.named_steps["tfidf"], pipe.named_steps["clf"]
    probs = pipe.predict_proba([text])[0]
    classes = list(clf.classes_)
    proba = {c: float(p) for c, p in zip(classes, probs)}
    top = max(proba, key=proba.get)

    vec = tfidf.transform([text])
    coef = _mean_coef(clf)[classes.index(top)]
    feats = tfidf.get_feature_names_out()
    idx = vec.indices
    contribs = [(feats[i], float(vec[0, i] * coef[i])) for i in idx]
    contribs = [c for c in contribs if c[1] > 0]
    contribs.sort(key=lambda c: c[1], reverse=True)
    return {
        "probabilities": proba,
        "predicted_class": top,
        "confidence": proba[top],
        "top_ngrams": [{"ngram": n, "contribution": round(v, 4)} for n, v in contribs[:top_k]],
    }
