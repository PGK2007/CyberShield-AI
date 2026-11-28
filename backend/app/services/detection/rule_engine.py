"""Deterministic, explainable rules for scam messages.

Each rule yields a Signal dict: {source, name, weight, evidence, phrases}.
Weights are additive points on a 0-100 scale; a protective rule has negative weight.
"""
from __future__ import annotations

import re

SHORTENERS = r"(?:bit\.ly|tinyurl\.com|t\.co|cutt\.ly|rb\.gy|goo\.gl|is\.gd)"
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"']+|\b" + SHORTENERS + r"/\S+", re.I)

AUTHORITY = re.compile(
    r"\b(cbi|central bureau of investigation|enforcement directorate|ed officer|narcotics(?: control bureau)?|ncb|"
    r"cyber ?crime(?: branch| cell)?|police|customs|rbi|reserve bank|trai|supreme court|high court|income tax officer)\b", re.I)
COERCION = re.compile(
    r"(digital arrest|video call|skype|do not disconnect|don't disconnect|stay on (?:the )?(?:video )?call|"
    r"secret investigation|do not (?:tell|inform)[^.]{0,40}(?:family|anyone|bank|relatives)|arrest warrant|"
    r"interrogat\w+|obstruct the investigation)", re.I)
HARVEST = re.compile(
    r"(share (?:your |the )?(?:otp|pin|cvv|password)|enter (?:your )?upi pin|upi pin to receive|"
    r"verification account|safe (?:verification )?account|secure supervised account|share your bank (?:balance|account)|"
    r"send (?:the )?otp|aadhaar (?:otp|number) and|processing fee|registration fee|bail security|"
    r"scan this qr)", re.I)
URGENCY = re.compile(
    r"(account (?:will be )?(?:blocked|frozen|suspended)|(?:blocked|frozen|disconnected|deactivated) (?:today|tonight|in \d+ hours?)|"
    r"disconnected tonight|within (?:\d+|24) hours?|in 2 hours|expires? today|immediately|offer valid for \d+ minutes|"
    r"kyc (?:has )?expired|kyc pending)", re.I)
LURE = re.compile(r"(you (?:have )?won|lottery|kbc|cashback offer|earn rs [\d,]+ daily|liking youtube|work from home job|"
                  r"refund of rs|accept the upi collect)", re.I)
SAFE_PROTECT = re.compile(
    r"(do not share (?:this )?(?:otp|code|pin)[^.]{0,30}(?:with anyone)?|never asks for your (?:otp|pin|password)|"
    r"if not you, call the number on the back of your card|share the delivery code \d+ only with the delivery partner)", re.I)
OFFICIAL_DOMAIN = re.compile(r"\b[\w.-]+\.gov\.in\b|\bincometax\.gov\.in\b|\buidai\.gov\.in\b", re.I)
TXN_CONTEXT = re.compile(r"(is your otp|otp for (?:login|transaction|txn)|debited from a/c|credited to a/c|ref(?:erence)? ?(?:no)? ?\d{6,})", re.I)


def _find(rx: re.Pattern, text: str) -> list[str]:
    seen, out = set(), []
    for m in rx.finditer(text):
        s = m.group(0)
        if s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return out


def _signal(name: str, weight: int, phrases: list[str], desc: str) -> dict:
    return {"source": "rule", "name": name, "weight": weight, "evidence": f"{desc}: " + ", ".join(f'"{p}"' for p in phrases[:5]),
            "phrases": phrases}


def run_rules(text: str) -> list[dict]:
    sig: list[dict] = []

    auth = _find(AUTHORITY, text)
    if auth:
        sig.append(_signal("Authority impersonation", 15 if len(auth) == 1 else 20, auth, "Mentions government/enforcement bodies"))

    coercion = _find(COERCION, text)
    if coercion:
        sig.append(_signal("Coercion & isolation", min(20 + 8 * (len(coercion) - 1), 40), coercion, "Pressure/isolation language"))

    harvest = _find(HARVEST, text)
    if harvest:
        sig.append(_signal("Financial / PIN harvesting", min(25 + 8 * (len(harvest) - 1), 40), harvest, "Requests money, PIN or OTP"))

    urg = _find(URGENCY, text)
    if urg:
        sig.append(_signal("Urgency threat", min(10 + 4 * (len(urg) - 1), 20), urg, "Artificial deadline"))

    lure = _find(LURE, text)
    if lure:
        sig.append(_signal("Reward / job lure", 20, lure, "Too-good-to-be-true offer"))

    urls = _find(URL_RE, text)
    if urls:
        short = [u for u in urls if re.search(SHORTENERS, u, re.I) or re.search(r"\.(xyz|top|click|tk|loan|apk)(?:/|$)", u, re.I)]
        if short:
            sig.append(_signal("Suspicious/shortened URL in text", 18, short, "Shortened or high-risk-TLD link"))
        elif any(u.lower().startswith("http://") for u in urls):
            sig.append(_signal("Non-HTTPS link in text", 6, urls, "Unencrypted link"))

    # Protective rule: genuine OTP/transaction alerts warn the user not to share the code.
    protect = _find(SAFE_PROTECT, text)
    risky = bool(auth or coercion or harvest or urls and any(re.search(SHORTENERS, u, re.I) for u in urls))
    if protect and not risky:
        sig.append(_signal("Protective: bank-style anti-sharing warning", -25, protect, "Message warns the user NOT to share the code"))
    elif TXN_CONTEXT.search(text) and not risky and not urg:
        sig.append(_signal("Protective: transactional alert format", -10, _find(TXN_CONTEXT, text), "Standard transaction/OTP alert"))
    if OFFICIAL_DOMAIN.search(text) and not risky:
        sig.append(_signal("Protective: official .gov.in reference", -10, _find(OFFICIAL_DOMAIN, text), "Points to an official domain"))
    return sig
