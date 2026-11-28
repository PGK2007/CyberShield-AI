"""Hybrid, non-double-counting risk scorer + unified result builder.

Message score = clamp( ML_base + rule_adjustment , 0, 100 )
  ML_base         = 60 * P(scam) where P(scam) = 1 - P(safe)    (0..60)
  rule_adjustment = sum of rule weights, but the *positive* total is capped so that
                    rules and ML together cannot exceed 100, and rules whose evidence the
                    ML model already explains (overlapping phrases) are discounted 30%.
Negative (protective) rules always apply in full.
"""
from __future__ import annotations

import time
import uuid

MODEL_VERSION = "hybrid-v1.0.0"
ML_MAX = 60


def risk_level(score: int) -> str:
    if score < 25:
        return "Safe"
    if score < 55:
        return "Suspicious"
    if score < 80:
        return "High"
    return "Critical"


def actions_for(level: str, scan_type: str) -> list[str]:
    if level == "Safe":
        return ["No strong scam indicators found. Still, never share OTP, UPI PIN or passwords with anyone.",
                "When unsure, contact your bank using the number printed on your card or official app."]
    base = ["Do not click links, call back, or install anything from this content.",
            "Never share OTP, UPI PIN, CVV, passwords or Aadhaar details."]
    if scan_type == "apk":
        base.append("Do not install this APK. Install apps only from the Google Play Store.")
    if level in ("High", "Critical"):
        return ["Stop all communication immediately.",
                "Report fraud on the National Cyber Crime Helpline 1930 or at cybercrime.gov.in.",
                *base,
                "If money was already sent, call 1930 immediately (the first hour matters most) and inform your bank.",
                "Remember: no Indian agency (CBI, ED, Police, TRAI, RBI) arrests anyone over a video call or asks for money to 'verify' you."]
    return [*base, "If you have doubts, verify through official websites or helplines (not numbers from the message).",
            "You can report suspicious content at cybercrime.gov.in."]


def plain_language(level: str) -> str:
    return {"Safe": "This looks safe. Still, never share your OTP or PIN.",
            "Suspicious": "Be careful. This could be a scam. Do not click or reply. Ask a family member.",
            "High": "This is very likely a SCAM. Do not reply, do not pay. Call 1930 for help.",
            "Critical": "DANGER: This is a SCAM. Stop now. Do not pay or share anything. Call 1930."}[level]


def build_result(*, scan_type: str, score: int, category: str, confidence: float, signals: list[dict],
                 highlighted: list[str], explanation: str, limitations: str, started: float) -> dict:
    score = max(0, min(100, int(round(score))))
    level = risk_level(score)
    clean = [{"source": s["source"], "name": s["name"], "weight": s["weight"], "evidence": s["evidence"]} for s in signals]
    return {
        "scan_id": str(uuid.uuid4()),
        "scan_type": scan_type,
        "risk_score": score,
        "risk_level": level,
        "category": category,
        "confidence": round(float(confidence), 4),
        "analysis_time_ms": round((time.perf_counter() - started) * 1000, 2),
        "model_version": MODEL_VERSION,
        "signals": clean,
        "highlighted_phrases": highlighted,
        "explanation": explanation,
        "recommended_actions": actions_for(level, scan_type),
        "plain_language_summary": plain_language(level),
        "limitations": limitations,
    }


MSG_LIMITS = ("Automated analysis uses pattern rules and a small TF-IDF model trained on a curated dataset; "
              "it can miss novel scams and may flag unusual legitimate messages. Treat it as decision support, not proof.")


def score_message(text: str, ml: dict, rule_signals: list[dict], da_signal: dict | None) -> dict:
    started = time.perf_counter()
    rules = list(rule_signals)
    if da_signal:
        rules.append(da_signal)

    p_safe = ml["probabilities"].get("safe", 0.0)
    p_scam = 1.0 - p_safe
    ml_points = round(ML_MAX * p_scam, 1)

    ml_terms = {t["ngram"].lower() for t in ml["top_ngrams"]}
    positive = 0.0
    negative = 0.0
    adjusted = []
    for s in rules:
        w = s["weight"]
        if w < 0:
            negative += w
            adjusted.append(s)
            continue
        overlap = any(any(tok in ph.lower() for tok in ml_terms) for ph in s.get("phrases", []))
        eff = round(w * 0.7, 1) if overlap else float(w)
        positive += eff
        adjusted.append({**s, "weight": eff,
                         "evidence": s["evidence"] + (" (30% discount: ML already weighs these terms)" if overlap else "")})
    positive = min(positive, 100 - ml_points)  # cap: ML + rules never exceed 100
    total = ml_points + positive + negative

    signals = [{"source": "ml", "name": "TF-IDF + LR scam probability", "weight": ml_points,
                "evidence": f"P(scam)={p_scam:.2f}; top n-grams: " + ", ".join(t["ngram"] for t in ml["top_ngrams"]) if ml["top_ngrams"]
                else f"P(scam)={p_scam:.2f}"}] + adjusted
    # Scale signal weights if the positive cap was applied, so bars sum to the score.
    raw_pos = sum(s["weight"] for s in adjusted if s["weight"] > 0)
    if raw_pos > 0 and positive < raw_pos:
        f = positive / raw_pos
        for s in signals:
            if s["source"] == "rule" and s["weight"] > 0:
                s["weight"] = round(s["weight"] * f, 1)

    score = int(round(max(0, min(100, total))))
    predicted = ml["predicted_class"]
    if da_signal and da_signal["weight"] >= 45:
        category = "digital_arrest"
    elif predicted == "safe" and score >= 25:
        category = "phishing_upi_scam" if p_scam > 0.3 else "suspicious_unclassified"
    else:
        category = predicted
    if score < 25:
        category = "safe"

    highlighted = []
    for s in rules:
        for ph in s.get("phrases", []):
            if ph not in highlighted:
                highlighted.append(ph)

    if score < 25:
        explanation = ("No meaningful scam pattern was found. " +
                       ("Protective signals (e.g. a warning not to share the OTP) reduced the score. " if negative else "") +
                       f"The classifier gave a {p_scam:.0%} scam probability.")
    else:
        top = sorted([s for s in signals if s["weight"] > 0], key=lambda s: -s["weight"])[:3]
        explanation = (f"This message scored {score}/100 ({risk_level(score)}), categorised as {category.replace('_', ' ')}. "
                       "Main reasons: " + "; ".join(f"{s['name']} (+{s['weight']})" for s in top) + ". "
                       f"The classifier gave a {p_scam:.0%} scam probability.")
    return build_result(scan_type="message", score=score, category=category,
                        confidence=ml["confidence"], signals=signals, highlighted=highlighted,
                        explanation=explanation, limitations=MSG_LIMITS, started=started)
