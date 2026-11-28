"""Build tiny but structurally valid APK (ZIP + binary AndroidManifest.xml) fixtures for tests."""
from __future__ import annotations

import io
import struct
import zipfile


def build_axml(package: str, version: str, min_sdk: int, target_sdk: int, permissions: list[str]) -> bytes:
    strings: list[str] = []

    def s(x: str) -> int:
        if x not in strings:
            strings.append(x)
        return strings.index(x)

    tags = [("manifest", [("package", package), ("versionName", version)])]
    tags.append(("uses-sdk", [("minSdkVersion", min_sdk), ("targetSdkVersion", target_sdk)]))
    for p in permissions:
        tags.append(("uses-permission", [("name", p)]))

    chunks = b""
    for tag, attrs in tags:
        name_i = s(tag)
        body = b""
        for an, av in attrs:
            ai = s(an)
            if isinstance(av, int):
                body += struct.pack("<iiiHBBI", -1, ai, -1, 8, 0, 0x10, av)
            else:
                body += struct.pack("<iiiHBBI", -1, ai, s(av), 8, 0, 0x03, s(av))
        size = 36 + len(body)
        chunks += struct.pack("<HHIii", 0x0102, 16, size, 1, -1)
        chunks += struct.pack("<iiHHHHHH", -1, name_i, 20, 20, len(attrs), 0, 0, 0) + body

    enc = [x.encode("utf-16-le") for x in strings]
    offs, blob = [], b""
    for e in enc:
        offs.append(len(blob))
        blob += struct.pack("<H", len(e) // 2) + e + b"\x00\x00"
    while len(blob) % 4:
        blob += b"\x00"
    n = len(strings)
    str_start = 28 + 4 * n
    pool_size = str_start + len(blob)
    pool = struct.pack("<HHIIIIII", 0x0001, 28, pool_size, n, 0, 0, str_start, 0)
    pool += struct.pack(f"<{n}I", *offs) + blob
    total = 8 + len(pool) + len(chunks)
    return struct.pack("<HHI", 0x0003, 8, total) + pool + chunks


def build_apk(permissions: list[str], package: str = "com.example.app", dex: bool = True) -> bytes:
    full = [f"android.permission.{p}" for p in permissions]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("AndroidManifest.xml", build_axml(package, "1.2.3", 21, 33, full))
        if dex:
            z.writestr("classes.dex", b"dex\n035\x00" + b"\x00" * 64)
    return buf.getvalue()
