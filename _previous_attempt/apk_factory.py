"""Builds small *synthetic* APK-shaped ZIPs with a real binary AndroidManifest.xml (AXML).

Used by the seeder and the tests so the static analyzer is exercised on genuine binary manifests.
The produced files contain no executable code: classes.dex is a few placeholder bytes.
"""
from __future__ import annotations

import io
import struct
import zipfile

NULL = 0xFFFFFFFF


def _string_pool(strings: list[str]) -> bytes:
    blobs = []
    for s in strings:
        raw = s.encode("utf-16-le")
        b = struct.pack("<H", len(s)) + raw + b"\x00\x00"
        b += b"\x00" * ((4 - len(b) % 4) % 4)
        blobs.append(b)
    offsets, pos = [], 0
    for b in blobs:
        offsets.append(pos)
        pos += len(b)
    header_size = 28
    strings_start = header_size + 4 * len(strings)
    body = b"".join(blobs)
    size = strings_start + len(body)
    head = struct.pack("<HHIIIIII", 0x0001, header_size, size, len(strings), 0, 0, strings_start, 0)
    return head + struct.pack(f"<{len(offsets)}I", *offsets) + body


def _start_element(name_idx: int, attrs: list[tuple[int, int | None, int, int]]) -> bytes:
    """attrs: (name_idx, raw_string_idx|None, data_type, data)."""
    size = 36 + 20 * len(attrs)
    out = struct.pack("<HHIII", 0x0102, 16, size, 1, NULL)
    out += struct.pack("<IIHHHHHH", NULL, name_idx, 20, 20, len(attrs), 0, 0, 0)
    for aname, raw, dtype, data in attrs:
        out += struct.pack("<IIIHBBI", NULL, aname, NULL if raw is None else raw, 8, 0, dtype, data)
    return out


def build_manifest(package: str, permissions: list[str], version_name: str = "1.0", min_sdk: int = 21, target_sdk: int = 34) -> bytes:
    strings = ["manifest", "package", "versionName", "uses-sdk", "minSdkVersion", "targetSdkVersion",
               "uses-permission", "name", package, version_name] + list(permissions)
    idx = {s: i for i, s in enumerate(strings)}
    pool = _string_pool(strings)
    body = _start_element(idx["manifest"], [(idx["package"], idx[package], 0x03, idx[package]),
                                            (idx["versionName"], idx[version_name], 0x03, idx[version_name])])
    body += _start_element(idx["uses-sdk"], [(idx["minSdkVersion"], None, 0x10, min_sdk),
                                             (idx["targetSdkVersion"], None, 0x10, target_sdk)])
    for p in permissions:
        body += _start_element(idx["uses-permission"], [(idx["name"], idx[p], 0x03, idx[p])])
    total = 8 + len(pool) + len(body)
    return struct.pack("<HHI", 0x0003, 8, total) + pool + body


def make_apk(package: str, permissions: list[str], *, version_name: str = "1.0", min_sdk: int = 21,
             target_sdk: int = 34, signed: bool = True) -> bytes:
    perms = [p if "." in p else f"android.permission.{p}" for p in permissions]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", build_manifest(package, perms, version_name, min_sdk, target_sdk))
        zf.writestr("classes.dex", b"dex\n035\x00" + b"\x00" * 32)  # placeholder bytes, not code
        if signed:
            zf.writestr("META-INF/CERT.SF", "Signature-Version: 1.0\n")
            zf.writestr("META-INF/CERT.RSA", b"\x30\x82\x00\x00")
    return buf.getvalue()


TROJAN_PERMS = ["RECEIVE_SMS", "READ_SMS", "SEND_SMS", "BIND_ACCESSIBILITY_SERVICE", "SYSTEM_ALERT_WINDOW",
                "REQUEST_INSTALL_PACKAGES", "READ_CONTACTS", "INTERNET"]
