from app.services.privacy import PREVIEW_MAX, mask_identifier, mask_text, message_preview, sha256_text, url_preview


def test_long_message_is_hashed_and_truncated():
    text = "Transfer money now. " * 20
    prev = message_preview(text)
    assert len(text) > PREVIEW_MAX and len(prev) <= 81 and prev.endswith("…")
    assert sha256_text(text) != text and len(sha256_text(text)) == 64


def test_digits_and_handles_are_masked():
    assert "839201" not in message_preview("Your OTP is 839201. Do not share.")
    assert mask_text("pay ravi.kumar@oksbi now") == "pay ra***@oksbi now"
    assert mask_text("call 9876543210") == "call 98XXXXXX10"


def test_url_preview_drops_query():
    assert url_preview("https://x.com/login?token=SECRET#frag") == "https://x.com/login"


def test_identifier_masking():
    assert mask_identifier("https://evil.xyz/login?id=5") == "evil.xyz"
    assert mask_identifier("scammer123@ybl") == "sc***@ybl"
    assert mask_identifier("9876543210") == "98XXXXXX10"
    assert mask_identifier("+91 98765 43210").startswith("98") and "98765" not in mask_identifier("+91 98765 43210")
    assert mask_identifier("") == ""
