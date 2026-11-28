from app.services.intel.fingerprint import (assign_campaign, classify_query, extract_iocs, fingerprint, india_rules,
                                            ioc_hash, mask_ioc, similarity, skeleton)

E1 = "Dear consumer, your electricity power will be disconnected tonight at 9:30 PM because last month bill is not updated. Call 9876543210 immediately or pay at http://bit.ly/3kd9ab"
E2 = "Dear consumer, your electricity power will be disconnected tonight at 8:15 PM because last month bill is not updated. Call 9123456780 immediately or pay at http://cutt.ly/77xzq"
KYC_SBI = "Dear customer, your SBI account KYC has expired. Your account will be blocked today. Update PAN and Aadhaar immediately at http://sbi-kyc-4821.xyz/update"
KYC_HDFC = "Dear customer, your HDFC Bank account KYC has expired. Your account will be blocked today. Update PAN and Aadhaar immediately at http://hdfc-kyc-9923.top/update"
DA = "This is CBI officer. A FedEx parcel in your name contains MDMA tablets. You are under digital arrest. Join Skype now. Do not disconnect this call."


def sig(t):
    return fingerprint(t)[1]


def test_skeleton_masks_variable_parts():
    s = skeleton(E1)
    assert "9876543210" not in s and "bit.ly" not in s and "<phone>" in s and "<url>" in s and "<n>" in s


def test_template_variants_cluster_but_other_scams_do_not():
    assert similarity(sig(E1), sig(E2)) >= 0.8
    assert similarity(sig(KYC_SBI), sig(KYC_HDFC)) >= 0.8       # bank name is normalised
    assert similarity(sig(E1), sig(KYC_SBI)) < 0.3
    assert similarity(sig(DA), sig(E1)) < 0.3


def test_assign_campaign():
    rows = [("A", sig(E1)), ("B", sig(KYC_SBI)), ("A", sig(E2))]
    assert assign_campaign(sig(E2), rows) == "A"
    assert assign_campaign(sig(KYC_HDFC), rows) == "B"
    assert assign_campaign(sig(DA), rows) is None


def test_signature_hides_text():
    s = sig(E1)
    assert len(s) == 64 and all(isinstance(x, int) for x in s)


def test_extract_iocs_and_masking():
    t = "Pay to verify.rbi@okaxis or call +91 98765 43210, link www.sbi-kyc-update.xyz/login and http://bit.ly/abc123"
    iocs = dict.fromkeys(extract_iocs(t))
    assert ("phone", "9876543210") in iocs and ("upi", "verify.rbi@okaxis") in iocs
    assert ("domain", "sbi-kyc-update.xyz") in iocs and ("domain", "bit.ly") in iocs
    assert mask_ioc("phone", "9876543210") == "•••••••210"
    assert mask_ioc("upi", "verify.rbi@okaxis") == "v•••@okaxis"
    assert ioc_hash("phone", "+91 98765 43210") == ioc_hash("phone", "9876543210")


def test_email_is_not_upi():
    assert not [i for i in extract_iocs("write to help@example.com") if i[0] == "upi"]


def test_classify_query():
    assert classify_query("+91 98765-43210") == ("phone", "9876543210")
    assert classify_query("Verify.RBI@OkAxis") == ("upi", "verify.rbi@okaxis")
    assert classify_query("https://www.Evil-Bank.xyz/login")[0] == "domain"
    assert classify_query("a" * 64)[0] == "apk"


def test_india_rules():
    assert india_rules("phone", "9876543210")[0]["level"] == "warn"
    assert india_rules("phone", "1600123456")[0]["level"] == "info"
    assert india_rules("phone", "1400123456")[0]["level"] == "warn"
    assert india_rules("domain", "sbi-kyc-update.xyz")[0]["level"] == "warn"
    assert india_rules("domain", "sbi.bank.in")[0]["level"] == "info"
    assert india_rules("upi", "x@unknownpsp")[0]["level"] == "warn"
