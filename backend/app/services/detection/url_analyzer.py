"""Static URL analysis. Never performs any network request (no DNS, no HTTP)."""
from __future__ import annotations

import ipaddress
import math
import re
import time
from collections import Counter
from urllib.parse import urlsplit

from .scorer import build_result

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "cutt.ly", "rb.gy", "goo.gl", "is.gd"}
RISKY_TLDS = {"xyz", "top", "click", "tk", "apk", "loan", "gq", "ml", "cf", "work", "zip"}
BRANDS = ["sbi", "hdfc", "icici", "paytm", "phonepe", "gpay", "irctc", "epfo", "uidai", "incometax", "axisbank", "kotak"]
OFFICIAL = {
    "sbi": {"sbi.co.in", "onlinesbi.sbi", "onlinesbi.com", "sbi.bank.in"},
    "hdfc": {"hdfcbank.com", "hdfc.com", "hdfcbank.net"},
    "icici": {"icicibank.com", "icicidirect.com"},
    "paytm": {"paytm.com", "paytm.in"},
    "phonepe": {"phonepe.com"},
    "gpay": {"pay.google.com", "google.com"},
    "irctc": {"irctc.co.in"},
    "epfo": {"epfindia.gov.in", "epfo.gov.in"},
    "uidai": {"uidai.gov.in"},
    "incometax": {"incometax.gov.in", "incometaxindia.gov.in"},
    "axisbank": {"axisbank.com"},
    "kotak": {"kotak.com"},
}
HOMOGLYPH = str.maketrans({"0": "o", "1": "l", "3": "e", "5": "s", "$": "s"})


def entropy(s: str) -> float:
    if not s:
        return 0.0
    c = Counter(s)
    n = len(s)
    return -sum(v / n * math.log2(v / n) for v in c.values())


def registered_domain(host: str) -> str:
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in {"co", "gov", "org", "nic", "ac", "net"} and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def analyze_url(raw: str) -> dict:
    started = time.perf_counter()
    url = raw.strip()
    signals: list[dict] = []
    highlighted: list[str] = []

    def add(name, w, ev, phrase=None):
        signals.append({"source": "rule", "name": name, "weight": w, "evidence": ev})
        if phrase and phrase not in highlighted:
            highlighted.append(phrase)

    has_scheme = bool(re.match(r"^[a-z][a-z0-9+.-]*://", url, re.I))
    parse_url = url if has_scheme else "http://" + url
    try:
        parts = urlsplit(parse_url)
        host = (parts.hostname or "").lower()
    except ValueError:
        parts, host = None, ""
    if not host:
        return build_result(scan_type="url", score=50, category="invalid_url", confidence=0.3, signals=[
            {"source": "rule", "name": "Unparseable URL", "weight": 50, "evidence": "Could not extract a hostname"}],
            highlighted=[], explanation="The input could not be parsed as a URL, so it cannot be judged safe.",
            limitations=URL_LIMITS, started=started)

    scheme = parts.scheme.lower()
    if scheme != "https":
        add("Missing HTTPS", 12, f"Scheme is '{scheme}' (traffic is not encrypted)", scheme + "://")

    is_ip = False
    try:
        ipaddress.ip_address(host.strip("[]"))
        is_ip = True
    except ValueError:
        pass
    if is_ip:
        add("Raw IP address host", 25, f"Host is the IP {host}; legitimate services use domain names", host)

    if "@" in (parts.netloc or ""):
        add("Credential-masking '@' trick", 30, "URL contains '@' so the real host differs from what appears first", "@")

    if host in SHORTENERS or registered_domain(host) in SHORTENERS:
        add("URL shortener", 28, f"{host} hides the final destination", host)

    tld = host.rsplit(".", 1)[-1] if "." in host else ""
    if not is_ip and tld in RISKY_TLDS:
        add("High-risk TLD", 18, f".{tld} is heavily abused in scam campaigns", "." + tld)

    if "xn--" in host:
        add("Punycode / homograph domain", 30, "Domain uses punycode (xn--), often to imitate a trusted brand with look-alike letters", host)

    reg = registered_domain(host) if not is_ip else host
    label_part = reg.split(".")[0] if not is_ip else ""
    if not is_ip:
        full_flat = host.replace("-", "").replace(".", "")
        normalized = host.translate(HOMOGLYPH)
        for b in BRANDS:
            if b in normalized or b in full_flat:
                if reg not in OFFICIAL[b] and host not in OFFICIAL[b]:
                    add("Indian brand impersonation", 35,
                        f"Contains brand '{b}' but the registered domain is '{reg}', not an official one", b)
                    break

    sub_count = len(host.split(".")) - len(reg.split("."))
    if not is_ip and sub_count > 3:
        add("Excessive subdomains", 12, f"{sub_count} subdomain levels (more than 3)", host)

    if not is_ip and len(label_part) >= 8:
        e = entropy(label_part)
        if e > 3.5:
            add("High domain entropy", 10, f"Domain label '{label_part}' has Shannon entropy {e:.2f}, typical of generated names", label_part)

    if not is_ip and host.count("-") >= 3:
        add("Many hyphens in host", 8, f"{host.count('-')} hyphens in hostname", host)

    path_q = (parts.path or "") + ("?" + parts.query if parts.query else "")
    kw = re.findall(r"(kyc|verify|update|login|otp|reward|claim|refund|suspend)", path_q, re.I)
    if kw and any(s["weight"] > 0 for s in signals):
        add("Credential/KYC keywords in path", 8, "Path contains: " + ", ".join(sorted(set(k.lower() for k in kw))), kw[0])

    if not signals:
        signals.append({"source": "rule", "name": "No static risk indicators", "weight": 0,
                        "evidence": "Valid HTTPS domain with no suspicious traits"})
    if host in OFFICIAL_ALL and scheme == "https" and not any(s["weight"] > 0 for s in signals):
        signals.append({"source": "rule", "name": "Protective: known official domain", "weight": -10,
                        "evidence": f"{host} belongs to a recognised official Indian domain"})

    score = max(0, min(100, sum(s["weight"] for s in signals)))
    if score >= 80 or any(s["name"] == "Indian brand impersonation" for s in signals) and score >= 55:
        category = "phishing_url"
    elif score >= 25:
        category = "suspicious_url"
    else:
        category = "safe"
    conf = min(0.95, 0.55 + score / 200) if score >= 25 else 0.8
    pos = sorted([s for s in signals if s["weight"] > 0], key=lambda s: -s["weight"])
    explanation = (f"URL scored {score}/100 using static inspection only (no request was made to the site). " +
                   ("Main reasons: " + "; ".join(f"{s['name']} (+{s['weight']})" for s in pos[:3]) + "."
                    if pos else "No suspicious structural traits were found."))
    return build_result(scan_type="url", score=score, category=category, confidence=conf, signals=signals,
                        highlighted=highlighted, explanation=explanation, limitations=URL_LIMITS, started=started)


OFFICIAL_ALL = {d for ds in OFFICIAL.values() for d in ds} | {"www." + d for ds in OFFICIAL.values() for d in ds} | \
               {"rbi.org.in", "www.rbi.org.in", "cybercrime.gov.in", "www.cybercrime.gov.in", "onlinesbi.sbi", "www.onlinesbi.sbi",
                "netbanking.hdfcbank.com", "www.hdfcbank.com", "www.sbi.co.in", "www.irctc.co.in"}

URL_LIMITS = ("Static analysis only: the site was not visited, so newly registered, compromised or well-crafted phishing "
              "domains may look clean, and brand matching covers a fixed list of Indian brands.")
