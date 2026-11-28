"""Idempotent demo seeder. Run after `alembic upgrade head`:  python scripts/seed.py

Scans are produced by running the REAL analyzers on realistic samples (not hand-typed scores).
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, select  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models.report import Report  # noqa: E402
from app.models.scan import ScanRecord  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.detection.apk_analyzer import analyze_apk  # noqa: E402
from app.services.detection.digital_arrest import detect as da_detect  # noqa: E402
from app.services.detection.rule_engine import run_rules  # noqa: E402
from app.services.detection.scorer import score_message  # noqa: E402
from app.services.detection.url_analyzer import analyze_url  # noqa: E402
from app.services.ml import predictor  # noqa: E402
from app.models.intel import IntelEvent  # noqa: E402
from app.services.intel.store import record_intel  # noqa: E402
from app.services.privacy import mask_identifier, mask_preview, sha256  # noqa: E402
from tests.apk_builder import build_apk  # noqa: E402

MESSAGES = [
    "This is CBI officer. A FedEx parcel in your name contains MDMA tablets. You are under digital arrest. Join Skype now. Do not disconnect this call. Do not tell your family, this is a secret investigation. Transfer Rs 48,000 to the RBI safe verification account.",
    "Your Aadhaar is linked to a money laundering case. A fake arrest warrant has been issued by Mumbai Cyber Crime branch. Stay on video call until verification is complete. Deposit Rs 75,000 in the government verification account to prove your innocence.",
    "TRAI notice: your mobile number 9876501234 will be disconnected in 2 hours due to illegal activity. Press 9 to speak to Narcotics Control Bureau officer. Do not disconnect this call.",
    "Dear customer, your SBI account KYC has expired. Your account will be blocked today. Update PAN and Aadhaar immediately at http://sbi-kyc-4821.xyz/update",
    "Dear consumer, your electricity power will be disconnected tonight at 9:30 PM because last month bill is not updated. Call 9812345678 immediately or pay at http://bit.ly/3kd9ab",
    "You have received a refund of Rs 5,000. Accept the UPI collect request and enter your UPI PIN to receive the money now.",
    "839201 is your OTP for transaction of Rs 450 at Swiggy. Do not share this OTP with anyone. HDFC Bank never asks for your OTP.",
    "Payment received. Thank you for paying your electricity bill of Rs 1,840 for consumer no 1234567890. Receipt no 99887766.",
]
URLS = ["http://sbi-kyc-update.xyz/login", "https://xn--sbi-9ra.co.in/netbanking", "https://www.rbi.org.in",
        "http://192.168.44.12/pay/upi", "https://bit.ly/3xYzAbC", "https://www.incometax.gov.in/iec/foportal"]
APKS = [
    ("kyc_update.apk", "com.fake.sbi.kyc", ["RECEIVE_SMS", "SYSTEM_ALERT_WINDOW", "REQUEST_INSTALL_PACKAGES", "INTERNET", "READ_CONTACTS"]),
    ("PM_Kisan_Yojana.apk", "com.pmkisan.apply", ["READ_SMS", "BIND_ACCESSIBILITY_SERVICE", "READ_CONTACTS", "SEND_SMS"]),
    ("calculator_pro.apk", "com.tools.calc", ["INTERNET", "ACCESS_NETWORK_STATE"]),
    ("RTO_Challan.apk", "com.rto.challan", ["RECEIVE_SMS", "SYSTEM_ALERT_WINDOW", "READ_CALL_LOG"]),
]
REPORTS = [
    ("digital_arrest", "+91 98765 43210", "Caller claimed to be CBI and said a FedEx parcel had drugs. Asked me to stay on a Skype video call and transfer money to a 'safe account'.", "approved"),
    ("phishing_upi_scam", "kyc.helpdesk@okaxis", "Message asked me to enter UPI PIN to receive a Rs 5,000 refund.", "approved"),
    ("fake_customer_care", "1800 xxx fake care", "Googled my bank's customer care and called the top result; they asked for remote-access app installation.", "approved"),
    ("malicious_apk", "http://pm-kisan-yojana.apk", "WhatsApp group shared an APK for PM Kisan benefits; phone started showing overlays.", "pending"),
    ("job_task_fraud", "t.me/earnfast492", "Telegram job offering Rs 3,000/day for liking YouTube videos, then asked for a deposit.", "pending"),
    ("sim_swap", "9123456780", "Suddenly lost mobile network, then got bank SMS about transactions I did not make.", "rejected"),
]


def seed_intel(db):
    """Populate the Scam Campaign Radar by running realistic scam-template variants through the REAL
    fingerprint + clustering engine. Phone numbers are illustrative demo values."""
    import random
    if db.scalar(select(func.count()).select_from(IntelEvent)):
        return
    rng = random.Random(11)
    P1, P2, P3 = "9876543211", "9876543212", "9876543213"
    families = [
        # (days_back_weights, templates)
        ([0, 0, 0, 1, 1, 2, 3], ["Dear consumer, your electricity power will be disconnected tonight at {t} PM because last month bill is not updated. Call {p} immediately or pay at http://bit.ly/{x}"]),
        ([0, 1, 2, 2, 3, 4, 5, 5], ["Dear customer, your {b} account KYC has expired. Your account will be blocked today. Update PAN and Aadhaar immediately at http://{bl}-kyc-{n}.xyz/update or call {p}"]),
        ([0, 1, 1, 3, 4, 5], ["This is {a}. A {c} parcel in your name contains illegal items. You are under digital arrest. Join Skype now. Do not disconnect this call. Transfer Rs {n}00 to safeaccount@ybl for verification. Call {p}"]),
        ([1, 2, 4, 6], ["You have received a refund of Rs {n}00. Accept the UPI collect request and enter your UPI PIN to receive the money now. Contact refund.help@okaxis"]),
    ]
    pool = {"t": ["8:15", "9:30", "10:00", "7:45"], "b": ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank"], "bl": ["sbi", "hdfc", "icici", "axis"],
            "a": ["CBI officer", "Mumbai Cyber Crime branch", "Narcotics Control Bureau officer"], "c": ["FedEx", "DHL", "Blue Dart"]}
    phones = [P1, P1, P2, P3]
    for fam_i, (days, temps) in enumerate(families):
        for i, d in enumerate(days):
            txt = temps[0].format(t=rng.choice(pool["t"]), b=rng.choice(pool["b"]), bl=rng.choice(pool["bl"]), a=rng.choice(pool["a"]),
                                  c=rng.choice(pool["c"]), n=rng.randrange(20, 99), x=f"{rng.randrange(100,999)}ab",
                                  p=P1 if (fam_i in (0, 1) and i % 2 == 0) else rng.choice(phones))
            res = score_message(txt, predictor.predict(txt), run_rules(txt), da_detect(txt))
            when = datetime.now(timezone.utc) - timedelta(days=d, hours=rng.randrange(0, 20), minutes=rng.randrange(0, 59))
            record_intel(db, source="scan", kind="message", text=txt, category=res["category"], risk=res["risk_score"], created_at=when)
    for stype, ident in (("digital_arrest", "9876543212"), ("phishing_upi_scam", "refund.help@okaxis"), ("phishing_upi_scam", "sbi-kyc-4821.xyz")):
        from app.services.intel.fingerprint import classify_query
        k, v = classify_query(ident)
        record_intel(db, source="report", kind="report", iocs=[(k, v)], category=stype)


def main():
    Base.metadata.create_all(engine)  # no-op when alembic already created tables
    db = SessionLocal()
    try:
        def ensure(email, pw, name, role):
            u = db.scalar(select(User).where(User.email == email))
            if not u:
                u = User(email=email, hashed_password=hash_password(pw), full_name=name, role=role)
                db.add(u)
                db.commit()
            return u

        demo = ensure("demo@cybershield.in", "Demo@1234", "Demo User", "user")
        admin = ensure("admin@cybershield.in", "Admin@1234", "Admin", "admin")

        n_scans = db.scalar(select(func.count()).select_from(ScanRecord).where(ScanRecord.user_id == demo.id))
        if n_scans < 20:
            items = []
            for m in MESSAGES:
                items.append((score_message(m, predictor.predict(m), run_rules(m), da_detect(m)), mask_preview(m), sha256(m)))
            for u in URLS:
                items.append((analyze_url(u), u[:120], sha256(u)))
            for fn, pkg, perms in APKS:
                raw = build_apk(perms, package=pkg)
                r = analyze_apk(raw, fn)
                items.append((r, f"{fn} ({pkg})", r["apk"]["sha256"]))
            # 8 + 6 + 4 = 18 -> add two extra message scans for 20 total
            for m in ("Hey Rahul! Are we still meeting for dinner on Saturday?",
                      "Congratulations! You won Rs 25,00,000 in KBC lottery. Share your bank account number and OTP. Pay processing fee Rs 2,500 at http://cutt.ly/9981qk"):
                items.append((score_message(m, predictor.predict(m), run_rules(m), da_detect(m)), mask_preview(m), sha256(m)))
            now = datetime.now(timezone.utc)
            for i, (res, preview, h) in enumerate(items):
                if db.get(ScanRecord, res["scan_id"]):
                    continue
                res["saved"] = True
                db.add(ScanRecord(id=res["scan_id"], user_id=demo.id, scan_type=res["scan_type"], input_preview=preview,
                                  input_hash=h, risk_score=res["risk_score"], risk_level=res["risk_level"],
                                  category=res["category"], result_json=res,
                                  created_at=now - timedelta(days=(i * 7) // len(items), hours=i * 3 % 24, minutes=i * 7)))
            db.commit()

        if db.scalar(select(func.count()).select_from(Report)) < 6:
            for stype, ident, desc, status in REPORTS:
                db.add(Report(user_id=demo.id, scam_type=stype, identifier_masked=mask_identifier(ident), description=desc,
                              status=status, reviewer_note="Verified against multiple reports." if status == "approved" else ""))
            db.commit()

        seed_intel(db)
        print("Seed complete:",
              db.scalar(select(func.count()).select_from(User)), "users,",
              db.scalar(select(func.count()).select_from(ScanRecord)), "scans,",
              db.scalar(select(func.count()).select_from(Report)), "reports")
    finally:
        db.close()


if __name__ == "__main__":
    main()
