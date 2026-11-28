import hashlib

import pytest

from app.services.detection.apk_analyzer import MAX_BYTES, ApkError, _parse_axml, analyze_apk
from app.services.detection.url_analyzer import analyze_url, entropy
from tests.apk_builder import build_apk, build_axml


def names(r):
    return {s["name"] for s in r["signals"]}


def test_fake_sbi_kyc_url_flagged():
    r = analyze_url("http://sbi-kyc-update.xyz/login")
    assert r["risk_level"] in ("High", "Critical")
    assert {"Missing HTTPS", "High-risk TLD", "Indian brand impersonation"} <= names(r)


def test_punycode_homograph():
    r = analyze_url("https://xn--sbi-9ra.co.in/netbanking")
    assert "Punycode / homograph domain" in names(r)
    assert r["risk_score"] >= 25


def test_official_rbi_portal_is_safe():
    r = analyze_url("https://www.rbi.org.in")
    assert r["risk_level"] == "Safe"


def test_official_sbi_is_safe():
    assert analyze_url("https://www.sbi.co.in/web/personal-banking")["risk_level"] == "Safe"


def test_raw_ip_and_at_trick_and_shortener():
    assert "Raw IP address host" in names(analyze_url("http://192.168.10.5/pay"))
    assert "Credential-masking '@' trick" in names(analyze_url("https://www.sbi.co.in@evil.top/login"))
    assert "URL shortener" in names(analyze_url("https://bit.ly/3abcd"))
    assert "Raw IP address host" in names(analyze_url("http://[2001:db8::1]/x"))


def test_excessive_subdomains_and_entropy():
    assert "Excessive subdomains" in names(analyze_url("https://a.b.c.d.example.com"))
    assert entropy("aaaa") == 0
    assert "High domain entropy" in names(analyze_url("https://xk3qz9v7mw2pt.com"))


def test_unparseable_input():
    assert analyze_url("")["category"] == "invalid_url"


def test_url_analyzer_makes_no_network_calls(monkeypatch):
    import socket

    def boom(*a, **k):
        raise AssertionError("network used")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)
    analyze_url("http://sbi-kyc-update.xyz/login")


# ------------------------------------------------------------------ APK
def test_axml_roundtrip():
    info = _parse_axml(build_axml("com.a.b", "9.9", 21, 34, ["android.permission.READ_SMS"]))
    assert info["package"] == "com.a.b" and info["version_name"] == "9.9"
    assert info["min_sdk"] == 21 and info["target_sdk"] == 34
    assert info["permissions"] == ["android.permission.READ_SMS"]


def test_banking_trojan_combo_critical():
    raw = build_apk(["RECEIVE_SMS", "SYSTEM_ALERT_WINDOW", "REQUEST_INSTALL_PACKAGES", "INTERNET"], package="com.fake.kyc")
    r = analyze_apk(raw, "kyc.apk")
    assert r["risk_level"] in ("High", "Critical") and r["risk_score"] >= 70
    assert r["apk"]["sha256"] == hashlib.sha256(raw).hexdigest()
    assert r["apk"]["package_name"] == "com.fake.kyc"
    assert "High-Risk Permission Profile" in " ".join(names(r))
    assert "INTERNET" in r["apk"]["permissions"]


def test_benign_apk_safe():
    r = analyze_apk(build_apk(["INTERNET", "ACCESS_NETWORK_STATE"]))
    assert r["risk_level"] == "Safe"


def test_apk_validation_errors():
    with pytest.raises(ApkError):
        analyze_apk(b"not a zip")
    with pytest.raises(ApkError):
        analyze_apk(b"")
    with pytest.raises(ApkError):
        analyze_apk(b"\x00" * (MAX_BYTES + 1))
    import io, zipfile
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("hello.txt", "x")
    with pytest.raises(ApkError):
        analyze_apk(b.getvalue())
