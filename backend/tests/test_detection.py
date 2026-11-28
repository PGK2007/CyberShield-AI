"""Message detection: ML, rules, hard negatives, non-double-counting scorer."""
import pytest

from app.services.detection.digital_arrest import detect as da_detect
from app.services.detection.rule_engine import run_rules
from app.services.detection.scorer import risk_level, score_message
from app.services.ml import predictor

REQUIRED_KEYS = {"scan_id", "scan_type", "risk_score", "risk_level", "category", "confidence", "analysis_time_ms",
                 "model_version", "signals", "highlighted_phrases", "explanation", "recommended_actions", "limitations"}


def scan(text):
    return score_message(text, predictor.predict(text), run_rules(text), da_detect(text))


DIGITAL_ARREST = ("This is CBI officer. A FedEx parcel in your name contains MDMA tablets. You are under digital arrest. "
                  "Join Skype now. Do not disconnect this call. Do not tell your family, this is a secret investigation. "
                  "Transfer the amount to the RBI safe verification account for audit.")
ELECTRICITY = ("Dear consumer, your electricity power will be disconnected tonight at 9:30 PM because last month bill is not "
               "updated. Call 9876543210 immediately or pay at http://bit.ly/3kd9ab")
UPI_TRAP = ("You have received a refund of Rs 5,000. Accept the UPI collect request and enter your UPI PIN to receive the "
            "money now. PhonePe cashback offer valid for 10 minutes.")
HDFC_OTP = ("839201 is your OTP for transaction of Rs 450 at Swiggy. Do not share this OTP with anyone. HDFC Bank never "
            "asks for your OTP.")


def test_ml_returns_probabilities_and_top5_ngrams():
    r = predictor.predict(DIGITAL_ARREST)
    assert abs(sum(r["probabilities"].values()) - 1) < 1e-6
    assert r["predicted_class"] == "digital_arrest"
    assert 1 <= len(r["top_ngrams"]) <= 5
    assert all(t["contribution"] > 0 for t in r["top_ngrams"])


def test_metrics_file_has_real_numbers():
    m = predictor.load_metrics()
    for k in ("accuracy", "precision_macro", "recall_macro", "f1_macro", "confusion_matrix", "dataset_size"):
        assert k in m
    assert m["dataset_size"] >= 360


def test_digital_arrest_is_critical():
    r = scan(DIGITAL_ARREST)
    assert r["risk_level"] == "Critical" and r["category"] == "digital_arrest"
    assert REQUIRED_KEYS <= set(r)
    assert any("1930" in a for a in r["recommended_actions"])
    assert any("cybercrime.gov.in" in a for a in r["recommended_actions"])
    assert "digital arrest" in " ".join(r["highlighted_phrases"]).lower()


def test_electricity_scam_high_or_critical():
    assert scan(ELECTRICITY)["risk_score"] >= 55


def test_upi_trap_high_or_critical():
    assert scan(UPI_TRAP)["risk_score"] >= 55


@pytest.mark.parametrize("text", [
    HDFC_OTP,
    "Your OTP for login to Amazon is 482910. Valid for 10 minutes. Do not share OTP with anyone.",
    "Rs 1,250 debited from A/c XX4821 on 12-Mar-26 via UPI to Zomato. Ref 402938475612. If not you, call the number on the back of your card. - SBI",
    "Your order from Flipkart is out for delivery today. Share the delivery code 4821 only with the delivery partner at your door.",
    "Reminder from Income Tax Department: the last date to file ITR for AY 2025-26 is 31 July. File on the official portal incometax.gov.in.",
    "Payment received. Thank you for paying your electricity bill of Rs 1,840 for consumer no 1234567890. Receipt no 99887766.",
    "Hey Rahul! Are we still meeting for dinner on Saturday? Mom wants to know if you are coming home this weekend.",
])
def test_hard_negatives_score_safe(text):
    r = scan(text)
    assert r["risk_score"] < 25, (r["risk_score"], r["signals"])
    assert r["risk_level"] == "Safe"


def test_protective_rule_weight_is_minus_25():
    sigs = run_rules(HDFC_OTP)
    prot = [s for s in sigs if s["name"].startswith("Protective: bank-style")]
    assert prot and prot[0]["weight"] == -25


def test_protective_rule_does_not_rescue_scams():
    text = DIGITAL_ARREST + " Do not share this OTP with anyone."
    assert scan(text)["risk_score"] >= 80


def test_score_never_exceeds_100_and_signal_bars_sum_close():
    r = scan(DIGITAL_ARREST + " " + ELECTRICITY + " " + UPI_TRAP)
    assert r["risk_score"] <= 100
    assert sum(s["weight"] for s in r["signals"]) == pytest.approx(r["risk_score"], abs=3)


def test_risk_level_boundaries():
    assert [risk_level(x) for x in (0, 24, 25, 54, 55, 79, 80, 100)] == \
        ["Safe", "Safe", "Suspicious", "Suspicious", "High", "High", "Critical", "Critical"]


def test_digital_arrest_detector_needs_multiple_elements():
    assert da_detect("The police station is on Main Road.") is None
    assert da_detect(DIGITAL_ARREST)["weight"] >= 45
