"""Scam DNA: privacy-preserving fingerprints that link scam messages into campaigns.

Pipeline: message -> skeleton (variable parts replaced by placeholders) -> word 3-gram shingles
-> MinHash signature (64 ints). Two messages from the same scam *template* (different phone,
amount, link, bank name) get near-identical signatures, so they cluster into one campaign
without ever storing the message text. Pure Python, no extra dependencies.
"""
from __future__ import annotations

import hashlib
import random
import re
from typing import Iterable
from urllib.parse import urlsplit

NUM_PERM = 64
THRESHOLD = 0.5
_P = (1 << 61) - 1
_rng = random.Random(20260101)
_AB = [(_rng.randrange(1, _P), _rng.randrange(0, _P)) for _ in range(NUM_PERM)]

SHORT = r"(?:bit\.ly|tinyurl\.com|t\.co|cutt\.ly|rb\.gy|is\.gd)"
URL_RX = re.compile(r"(?:https?://|www\.)[^\s<>\"']+|\b" + SHORT + r"/\S+", re.I)
UPI_RX = re.compile(r"\b[\w.\-]{2,}@[a-z]{2,}\b(?!\.)", re.I)
PHONE_RX = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
AMT_RX = re.compile(r"(?:rs\.?|inr|₹)\s?[\d,]+(?:\.\d+)?", re.I)
NUM_RX = re.compile(r"\d+")
BANK_RX = re.compile(r"\b(?:sbi|state bank of india|hdfc(?: bank)?|icici(?: bank)?|axis(?: bank)?|kotak(?: bank)?|pnb|bank of baroda|canara(?: bank)?)\b", re.I)
AUTH_RX = re.compile(r"\b(?:cbi|enforcement directorate|narcotics(?: control bureau)?|ncb|trai|customs|cyber ?crime(?: branch| cell)?|rbi|supreme court|police)\b", re.I)
COURIER_RX = re.compile(r"\b(?:fedex|dhl|blue dart|india post)\b", re.I)
APP_RX = re.compile(r"\b(?:skype|whatsapp(?: video call)?|telegram|zoom)\b", re.I)
WALLET_RX = re.compile(r"\b(?:phonepe|google pay|gpay|paytm)\b", re.I)


def skeleton(text: str) -> str:
    t = text.lower()
    t = URL_RX.sub(" <url> ", t)
    t = UPI_RX.sub(" <upi> ", t)
    t = PHONE_RX.sub(" <phone> ", t)
    t = AMT_RX.sub(" <amt> ", t)
    t = NUM_RX.sub(" <n> ", t)
    for rx, tag in ((BANK_RX, "<bank>"), (AUTH_RX, "<auth>"), (COURIER_RX, "<courier>"), (APP_RX, "<app>"), (WALLET_RX, "<wallet>")):
        t = rx.sub(f" {tag} ", t)
    t = re.sub(r"[^a-z<>\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def shingles(skel: str, k: int = 3) -> list[str]:
    w = skel.split()
    if len(w) <= k:
        return [" ".join(w)] if w else []
    return [" ".join(w[i:i + k]) for i in range(len(w) - k + 1)]


def _h(s: str) -> int:
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "big")


def minhash(shs: Iterable[str]) -> list[int]:
    hs = [_h(s) for s in set(shs)] or [0]
    return [min((a * h + b) % _P for h in hs) for a, b in _AB]


def similarity(a: list[int], b: list[int]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x == y for x, y in zip(a, b)) / len(a)


def fingerprint(text: str) -> tuple[str, list[int]]:
    sk = skeleton(text)
    return sk, minhash(shingles(sk))


def assign_campaign(sig: list[int], rows: Iterable[tuple[str, list[int]]], thresh: float = THRESHOLD) -> str | None:
    """rows: (campaign_id, signature) newest first. First row per campaign is its representative."""
    seen: set[str] = set()
    best, best_s = None, 0.0
    for cid, other in rows:
        if cid in seen:
            continue
        seen.add(cid)
        s = similarity(sig, other)
        if s >= thresh and s > best_s:
            best, best_s = cid, s
    return best


# ---------------------------------------------------------------- identifiers (IOCs)
def _domain(u: str) -> str | None:
    try:
        host = urlsplit(u if re.match(r"^[a-z]+://", u, re.I) else "http://" + u).hostname
    except ValueError:
        return None
    return host.lower().removeprefix("www.") if host else None


def extract_iocs(text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for m in URL_RX.findall(text):
        d = _domain(m.rstrip(".,)"))
        if d:
            out.append(("domain", d))
    scrubbed = URL_RX.sub(" ", text)
    for m in UPI_RX.findall(scrubbed):
        out.append(("upi", m.lower()))
    for m in PHONE_RX.findall(scrubbed):
        out.append(("phone", re.sub(r"\D", "", m)[-10:]))
    return list(dict.fromkeys(out))


def normalise(kind: str, value: str) -> str:
    v = value.strip()
    if kind == "phone":
        return re.sub(r"\D", "", v)[-10:]
    if kind == "domain":
        return _domain(v) or v.lower()
    return v.lower()


def ioc_hash(kind: str, value: str) -> str:
    return hashlib.sha256(f"{kind}:{normalise(kind, value)}".encode()).hexdigest()


def mask_ioc(kind: str, value: str) -> str:
    v = normalise(kind, value)
    if kind == "phone":
        return "•" * 7 + v[-3:]
    if kind == "upi":
        u, _, h = v.partition("@")
        return f"{u[:1]}•••@{h}"
    if kind == "apk":
        return v[:12] + "…"
    return v


def classify_query(q: str) -> tuple[str, str]:
    s = q.strip()
    digits = re.sub(r"[\s\-+]", "", s)
    if re.fullmatch(r"[a-fA-F0-9]{64}", s):
        return "apk", s.lower()
    if re.fullmatch(r"(?:91)?[6-9]\d{9}", digits):
        return "phone", digits[-10:]
    if re.fullmatch(r"1[46]0\d{5,8}", digits):
        return "phone", digits
    if "@" in s and "/" not in s and "." not in s.split("@")[-1]:
        return "upi", s.lower()
    return "domain", normalise("domain", s)


UPI_HANDLES = {"oksbi", "okaxis", "okhdfcbank", "okicici", "ybl", "ibl", "axl", "paytm", "apl", "upi", "sbi", "icici", "hdfcbank", "axisbank"}
BRAND_WORDS = ["sbi", "hdfc", "icici", "paytm", "phonepe", "gpay", "irctc", "epfo", "uidai", "incometax", "axis", "kotak"]


def india_rules(kind: str, value: str) -> list[dict]:
    """India-specific sanity checks, based on public RBI/DoT/TRAI conventions."""
    v = normalise(kind, value)
    R: list[dict] = []
    if kind == "phone":
        if v.startswith("1600"):
            R.append({"level": "info", "text": "1600xx is the series reserved for registered bank/government service calls. Confirm the number on the bank's official site or the Sanchar Saathi portal."})
        elif v.startswith("140"):
            R.append({"level": "warn", "text": "140xx is the promotional-call series. A call on 140xx asking about your account, OTP or a case is suspicious."})
        elif len(v) == 10 and v[0] in "6789":
            R.append({"level": "warn", "text": "This is a personal mobile number. Banks, CBI, TRAI and other agencies do not use personal mobiles for official calls. If the caller claims to be one of them, treat it as a red flag, and report it via Chakshu on Sanchar Saathi."})
    elif kind == "domain":
        if v.endswith(".bank.in") or v.endswith(".gov.in") or v.endswith(".nic.in"):
            R.append({"level": "info", "text": "Official-format domain (.bank.in / .gov.in). Still check the exact spelling and that you typed it yourself."})
        elif any(b in v for b in BRAND_WORDS):
            R.append({"level": "warn", "text": "Contains a bank/service brand name but is not an official-format domain. RBI directed banks to move to .bank.in, so verify through the bank's official app or website."})
    elif kind == "upi":
        handle = v.partition("@")[2]
        R.append({"level": "info" if handle in UPI_HANDLES else "warn",
                  "text": f"@{handle} is {'a known payment-app/bank handle' if handle in UPI_HANDLES else 'an unfamiliar UPI handle'}. A handle does not prove who owns it; check the verified name shown before paying, and never 'pay to receive'."})
    return R
