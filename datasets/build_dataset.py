"""Generate datasets/indian_scams_v1.csv.

Curated, template-composed samples for three classes:
  digital_arrest      (120)  fake CBI/ED/NCB/TRAI/FedEx "digital arrest" scripts
  phishing_upi_scam   (120)  KYC expiry, bill disconnection, UPI collect traps, job/lottery scams
  safe                (120)  hard negatives: genuine OTPs, courier alerts, tax reminders, receipts, personal chat

Deterministic (seeded). Samples are de-duplicated; generation aborts if fewer than
the target number of distinct samples can be produced.
NOTE: samples are synthetic compositions of real-world scam patterns, not scraped
victim data, so metrics on this set are optimistic compared with real traffic.
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

PER_CLASS = 120
OUT = Path(__file__).resolve().parent / "indian_scams_v1.csv"
rng = random.Random(42)


def pick(xs):
    return rng.choice(xs)


def money(lo=500, hi=95000):
    return f"{rng.randrange(lo, hi, 50):,}"


def digits(n):
    return "".join(str(rng.randrange(10)) for _ in range(n))


def build(templates, n):
    out, seen, guard = [], set(), 0
    while len(out) < n and guard < 200000:
        guard += 1
        s = " ".join(pick(templates)().split())
        if s not in seen:
            seen.add(s)
            out.append(s)
    if len(out) < n:
        raise RuntimeError(f"only produced {len(out)} distinct samples, need {n}")
    return out


# ---------------------------------------------------------------- digital arrest
AUTH = ["CBI officer", "ED officer", "Narcotics Control Bureau officer", "Mumbai Cyber Crime branch",
        "Delhi Police Cyber Cell", "Customs department", "TRAI officer", "Supreme Court registry",
        "RBI compliance cell", "Andheri police station inspector"]
PARCEL = ["FedEx parcel", "DHL courier", "Blue Dart package", "parcel booked from Mumbai airport"]
CONTRABAND = ["MDMA tablets", "5 fake passports", "illegal drugs", "counterfeit currency", "suspicious banned items"]
CRIME = ["money laundering case", "narcotics trafficking case", "hawala transaction case", "terror funding case"]
APP = ["Skype", "WhatsApp video call", "Zoom", "Telegram"]
ISOLATE = ["Do not disconnect this call.", "Stay on video call until verification is complete.",
           "Do not tell your family or anyone, this is a secret investigation.",
           "Do not inform your bank or relatives, it will obstruct the investigation.",
           "You must stay on the call, leaving the camera is a criminal offence."]
PAY = ["Transfer the amount to the RBI safe verification account for audit; it will be refunded after clearance.",
       "Deposit Rs {m} in the government verification account to prove your innocence.",
       "Transfer your savings to the secure supervised account immediately, it will be returned after verification.",
       "Pay Rs {m} as bail security to avoid arrest tonight."]


def da1():
    return (f"This is {pick(AUTH)}. A {pick(PARCEL)} in your name contains {pick(CONTRABAND)}. "
            f"You are under digital arrest. Join {pick(APP)} now. {pick(ISOLATE)} "
            + pick(PAY).format(m=money()))


def da2():
    return (f"Your Aadhaar is linked to a {pick(CRIME)}. A fake arrest warrant has been issued by {pick(AUTH)}. "
            f"{pick(ISOLATE)} Verify your identity on {pick(APP)}. " + pick(PAY).format(m=money()))


def da3():
    return (f"TRAI notice: your mobile number {digits(10)} will be disconnected in 2 hours due to illegal activity "
            f"and complaints of obscene calls. Press 9 to speak to {pick(AUTH)}. {pick(ISOLATE)}")


def da4():
    return (f"Madam/Sir, I am calling from {pick(AUTH)}. Your SIM was used in a {pick(CRIME)}. "
            f"We are conducting a digital arrest and you will be interrogated over {pick(APP)}. {pick(ISOLATE)} "
            f"Share your bank balance and account details for verification. " + pick(PAY).format(m=money()))


def da5():
    return (f"Supreme Court order no {digits(6)}: arrest warrant issued against you. {pick(ISOLATE)} "
            f"Officer {pick(['Sharma','Verma','Rao','Khan','Patil','Singh'])} of {pick(AUTH)} will connect on {pick(APP)}. "
            + pick(PAY).format(m=money()))


# ---------------------------------------------------------------- phishing / UPI
BANK = ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak Bank", "PNB", "Bank of Baroda"]
LINK = ["http://bit.ly/{x}", "http://sbi-kyc-{x}.xyz/update", "https://tinyurl.com/{x}", "http://{x}-bank-verify.top/login",
        "http://cutt.ly/{x}", "http://kyc-update-{x}.click"]


def lk():
    return pick(LINK).format(x=digits(4) + pick(["ab", "xz", "qk", "mt"]))


def ph1():
    return (f"Dear customer, your {pick(BANK)} account KYC has expired. Your account will be blocked today. "
            f"Update PAN and Aadhaar immediately at {lk()}")


def ph2():
    return (f"Dear consumer, your electricity power will be disconnected tonight at 9:30 PM because last month bill "
            f"is not updated. Call {digits(10)} immediately or pay at {lk()}")


def ph3():
    return (f"You have received a refund of Rs {money(500,9000)}. Accept the UPI collect request and enter your UPI PIN "
            f"to receive the money now. {pick(['PhonePe','Google Pay','Paytm'])} cashback offer valid for 10 minutes.")


def ph4():
    return (f"Congratulations! You won Rs {money(100000,5000000)} in KBC lottery. To claim your reward share your "
            f"bank account number and OTP. Pay processing fee Rs {money(500,5000)} at {lk()}")


def ph5():
    return (f"Work from home job: earn Rs {money(2000,9000)} daily by liking YouTube videos. Join our Telegram group "
            f"{pick(['t.me/earnfast'+digits(3),'t.me/taskpay'+digits(3)])}. Pay registration fee Rs {money(300,2000)} first.")


def ph6():
    return (f"India Post: your parcel could not be delivered due to incomplete address. Update address within 24 hours "
            f"and pay Rs {pick([2,5,10,25])} redelivery fee at {lk()}")


def ph7():
    return (f"FASTag KYC pending. Your FASTag will be deactivated today. Complete verification at {lk()} "
            f"or your PAN will be linked-failed and Aadhaar suspended.")


def ph8():
    return (f"Urgent: your {pick(BANK)} credit card reward points worth Rs {money(1000,9000)} expire today. "
            f"Redeem now by installing the app from {lk()} and share the OTP.")


def ph9():
    return (f"Hello, I accidentally sent Rs {money()} to your UPI. Please send it back, I am in an emergency. "
            f"Also scan this QR and enter your UPI PIN to receive the remaining amount.")


# ---------------------------------------------------------------- safe (hard negatives)
MERCH = ["Swiggy", "Zomato", "Amazon", "Flipkart", "BigBasket", "IRCTC", "Uber", "Myntra", "BookMyShow"]
BANKS = ["HDFC Bank", "SBI", "ICICI Bank", "Axis Bank", "Kotak Bank"]
NAMES = ["Rahul", "Priya", "Amit", "Neha", "Karthik", "Sneha", "Arjun", "Divya", "Vikram", "Meera"]


def sf1():
    return (f"{digits(6)} is your OTP for transaction of Rs {money(100,4000)} at {pick(MERCH)}. "
            f"Do not share this OTP with anyone. {pick(BANKS)} never asks for your OTP.")


def sf2():
    return (f"Your OTP for login to {pick(MERCH)} is {digits(6)}. Valid for 10 minutes. Do not share OTP with anyone.")


def sf3():
    return (f"Rs {money(100,20000)} debited from A/c XX{digits(4)} on {rng.randint(1,28):02d}-{pick(['Jan','Feb','Mar','Apr','May','Jun'])}-26 "
            f"via UPI to {pick(MERCH)}. Ref {digits(12)}. If not you, call the number on the back of your card. - {pick(BANKS)}")


def sf4():
    return (f"Your order from {pick(MERCH)} is out for delivery today. Delivery partner {pick(NAMES)} will call you. "
            f"Share the delivery code {digits(4)} only with the delivery partner at your door.")


def sf5():
    return (f"Reminder from Income Tax Department: the last date to file ITR for AY 2025-26 is 31 July. "
            f"File on the official portal incometax.gov.in. This is an automated reminder.")


def sf6():
    return (f"Payment received. Thank you for paying your electricity bill of Rs {money(300,4000)} for consumer no {digits(10)}. "
            f"Receipt no {digits(8)}. Next bill date {rng.randint(1,28)}th of next month.")


def sf7():
    return (f"Hi {pick(NAMES)}, the project review is moved to {rng.randint(2,6)} PM tomorrow in conference room {rng.randint(1,9)}. "
            f"Please bring the updated slides. Thanks, {pick(NAMES)}")


def sf8():
    return (f"Dear student, the semester {rng.randint(1,8)} examination timetable has been published on the university portal. "
            f"Hall tickets will be available from Monday. Contact the exam cell for queries.")


def sf9():
    return (f"Hey {pick(NAMES)}! Are we still meeting for dinner on Saturday? Mom wants to know if you are coming home "
            f"this weekend. Let me know, I will book the cab.")


def sf10():
    return (f"Your {pick(BANKS)} credit card statement for Rs {money(500,40000)} is generated. Minimum due Rs {money(100,2000)} "
            f"by due date. Pay via net banking or the official mobile app. Do not share card details or OTP with anyone.")


def sf11():
    return (f"Your train {digits(5)} PNR {digits(10)} is confirmed. Coach S{rng.randint(1,9)} berth {rng.randint(1,72)}. "
            f"Wishing you a happy journey. - IRCTC")


def sf12():
    return (f"Your Aadhaar-linked mobile number update request is received at the enrollment centre. "
            f"Request ID {digits(14)}. Track status on the official uidai.gov.in website.")


GEN = {
    "digital_arrest": [da1, da2, da3, da4, da5],
    "phishing_upi_scam": [ph1, ph2, ph3, ph4, ph5, ph6, ph7, ph8, ph9],
    "safe": [sf1, sf2, sf3, sf4, sf5, sf6, sf7, sf8, sf9, sf10, sf11, sf12],
}


def main():
    rows = []
    for label, temps in GEN.items():
        for text in build(temps, PER_CLASS):
            rows.append((text, label))
    rng.shuffle(rows)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["text", "label"])
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
