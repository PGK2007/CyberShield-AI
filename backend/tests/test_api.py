import io

from tests.apk_builder import build_apk

DA = ("This is CBI officer. You are under digital arrest. Join Skype now. Do not disconnect this call. "
      "Do not tell your family. Transfer money to the RBI safe verification account.")
LONG = DA + " Call 9876543210 now. " * 10


def test_message_scan_guest_not_saved(client):
    r = client.post("/api/v1/scans/message", json={"text": DA})
    assert r.status_code == 200
    j = r.json()
    assert j["risk_level"] == "Critical" and j["saved"] is False and j["model_version"] == "hybrid-v1.0.0"
    assert client.get("/api/v1/scans/history").status_code == 401


def test_message_validation(client):
    assert client.post("/api/v1/scans/message", json={"text": "hi"}).status_code == 422


def test_authenticated_scan_saved_with_privacy(client, auth):
    r = client.post("/api/v1/scans/message", json={"text": LONG}, headers=auth)
    assert r.status_code == 200 and r.json()["saved"] is True
    sid = r.json()["scan_id"]
    hist = client.get("/api/v1/scans/history", headers=auth).json()
    rec = next(h for h in hist if h["id"] == sid)
    assert len(rec["input_preview"]) <= 120 and "9876543210" not in rec["input_preview"]
    detail = client.get(f"/api/v1/scans/{sid}", headers=auth).json()
    assert detail["result"]["scan_id"] == sid
    from app.core.database import SessionLocal
    from app.models.scan import ScanRecord
    with SessionLocal() as db:
        row = db.get(ScanRecord, sid)
        assert len(row.input_hash) == 64


def test_url_and_delete_and_isolation(client, auth):
    r = client.post("/api/v1/scans/url", json={"url": "http://sbi-kyc-update.xyz/login"}, headers=auth)
    assert r.status_code == 200 and r.json()["risk_level"] in ("High", "Critical")
    sid = r.json()["scan_id"]
    other = client.post("/api/v1/auth/register", json={"email": "o@example.com", "password": "Passw0rd!"}).json()["access_token"]
    assert client.get(f"/api/v1/scans/{sid}", headers={"Authorization": f"Bearer {other}"}).status_code == 404
    assert client.delete(f"/api/v1/scans/{sid}", headers=auth).status_code == 204
    assert client.get(f"/api/v1/scans/{sid}", headers=auth).status_code == 404


def test_apk_upload(client, auth):
    raw = build_apk(["RECEIVE_SMS", "SYSTEM_ALERT_WINDOW", "REQUEST_INSTALL_PACKAGES"], package="com.evil.kyc")
    r = client.post("/api/v1/scans/apk", files={"file": ("kyc.apk", io.BytesIO(raw), "application/vnd.android.package-archive")}, headers=auth)
    assert r.status_code == 200
    j = r.json()
    assert j["risk_level"] in ("High", "Critical") and j["apk"]["package_name"] == "com.evil.kyc" and len(j["apk"]["sha256"]) == 64


def test_apk_rejects_non_apk(client):
    r = client.post("/api/v1/scans/apk", files={"file": ("x.apk", io.BytesIO(b"hello"), "application/octet-stream")})
    assert r.status_code == 400


def test_dashboard_stats_real(client, auth):
    j = client.get("/api/v1/dashboard/stats", headers=auth).json()
    assert j["total_scans"] >= 2 and len(j["trend_7d"]) == 7
    assert sum(j["category_breakdown"].values()) == j["total_scans"]
    assert j["model_metrics"]["dataset_size"] >= 360
    assert client.get("/api/v1/dashboard/stats").status_code == 401


def test_reports_flow(client, auth, admin_auth):
    r = client.post("/api/v1/reports", json={"scam_type": "digital_arrest", "identifier": "+91 98765 43210",
                                               "description": "Fake CBI call on Skype demanding money."}, headers=auth)
    assert r.status_code == 201
    rep = r.json()
    assert rep["identifier_masked"].endswith("210") and "98765" not in rep["identifier_masked"] and rep["status"] == "pending"
    assert client.patch(f"/api/v1/reports/{rep['id']}/review", json={"status": "approved"}, headers=auth).status_code == 403
    ok = client.patch(f"/api/v1/reports/{rep['id']}/review", json={"status": "approved", "reviewer_note": "ok"}, headers=admin_auth)
    assert ok.status_code == 200 and ok.json()["status"] == "approved"
    assert any(x["id"] == rep["id"] for x in client.get("/api/v1/reports", headers=admin_auth).json())
    assert client.patch("/api/v1/reports/99999/review", json={"status": "rejected"}, headers=admin_auth).status_code == 404


def test_campaign_radar_flow(client, auth):
    a = "Dear consumer, your electricity power will be disconnected tonight at 9:30 PM because last month bill is not updated. Call 9876500101 immediately or pay at http://bit.ly/aa1"
    b = "Dear consumer, your electricity power will be disconnected tonight at 8:15 PM because last month bill is not updated. Call 9876500101 immediately or pay at http://cutt.ly/bb2"
    r1 = client.post("/api/v1/scans/message", json={"text": a}).json()
    r2 = client.post("/api/v1/scans/message", json={"text": b}).json()
    assert r1["campaign"] and r2["campaign"] and r1["campaign"]["id"] == r2["campaign"]["id"]
    assert r2["campaign"]["sightings"] >= 2
    camps = client.get("/api/v1/intel/campaigns").json()
    assert any(c["id"] == r2["campaign"]["id"] for c in camps["campaigns"])
    lk = client.get("/api/v1/intel/lookup", params={"q": "+91 98765 00101"}).json()
    assert lk["type"] == "phone" and lk["sightings"] >= 2 and lk["verdict"]["level"] in ("Reported", "Known")
    assert lk["rule_findings"] and lk["masked"].endswith("101") and "98765" not in lk["masked"]
    unk = client.get("/api/v1/intel/lookup", params={"q": "9000000999"}).json()
    assert unk["verdict"]["level"] == "Unknown" and "not proof" in unk["note"].lower()
    g = client.get("/api/v1/intel/graph").json()
    assert {"campaigns", "identifiers", "links"} <= set(g)


def test_safe_message_not_added_to_radar(client):
    r = client.post("/api/v1/scans/message", json={"text": "839201 is your OTP for transaction of Rs 450 at Swiggy. Do not share this OTP with anyone."}).json()
    assert r["risk_level"] == "Safe" and r.get("campaign") is None
