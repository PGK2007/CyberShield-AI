from app.services.privacy import mask_identifier, mask_preview, sha256


def test_preview_masks_digits_and_truncates():
    p = mask_preview("Your OTP is 839201. Call 9876543210. " * 10)
    assert len(p) <= 120 and p.endswith("…")
    assert "839201" not in p and "9876543210" not in p


def test_short_text_kept_but_masked():
    assert mask_preview("OTP 482910 for you") == "OTP ••••10 for you"


def test_sha256_is_stable_64_hex():
    assert sha256("abc") == sha256(b"abc") and len(sha256("abc")) == 64


def test_identifier_masking():
    assert mask_identifier("+91 98765 43210").endswith("210") and "9876" not in mask_identifier("+91 98765 43210")
    assert mask_identifier("rahul@okaxis") == "r•••@okaxis"
    assert mask_identifier("http://evil.xyz") == "http://evil.xyz"
