"""Privacy helpers: masking and hashing of user inputs before persistence."""
import hashlib
import re


def sha256(data: str | bytes) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def mask_preview(text: str, limit: int = 120) -> str:
    """Mask digit runs (OTPs, phone, account numbers) and truncate to `limit` chars."""
    masked = re.sub(r"\d{4,}", lambda m: "•" * (len(m.group(0)) - 2) + m.group(0)[-2:], text.strip())
    masked = re.sub(r"\s+", " ", masked)
    return masked if len(masked) <= limit else masked[: limit - 1] + "…"


def mask_identifier(value: str) -> str:
    v = value.strip()
    if re.fullmatch(r"\+?[\d\s-]{8,15}", v):
        d = re.sub(r"\D", "", v)
        return "•" * (len(d) - 3) + d[-3:]
    if "@" in v and "/" not in v:
        user, _, dom = v.partition("@")
        return (user[:1] + "•••" if user else "•••") + "@" + dom
    return v[:80]
