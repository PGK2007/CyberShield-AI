"""Static APK analysis. The uploaded file is NEVER executed or installed; it is only read as bytes.

Strategy: size/ZIP validation -> SHA-256 -> parse binary AndroidManifest.xml with androguard
if available, otherwise with a built-in minimal AXML (Android binary XML) parser.
"""
from __future__ import annotations

import hashlib
import io
import struct
import time
import zipfile

from .scorer import build_result

MAX_BYTES = 25 * 1024 * 1024
LIMITS = ("High-Risk Permission Profile is a static heuristic based on the manifest only. No code was executed, so "
          "it does not confirm malicious behaviour; legitimate apps can request these permissions too.")

SMS = {"RECEIVE_SMS", "READ_SMS"}
OVERLAY = {"BIND_ACCESSIBILITY_SERVICE", "SYSTEM_ALERT_WINDOW"}
INSTALL = {"REQUEST_INSTALL_PACKAGES", "READ_CONTACTS"}
EXTRA = {"SEND_SMS": 6, "READ_CALL_LOG": 6, "CALL_PHONE": 4, "RECORD_AUDIO": 4, "READ_PHONE_STATE": 3,
         "REQUEST_IGNORE_BATTERY_OPTIMIZATIONS": 3, "RECEIVE_BOOT_COMPLETED": 2, "WRITE_SETTINGS": 3,
         "BIND_DEVICE_ADMIN": 10, "READ_PHONE_NUMBERS": 3}


class ApkError(ValueError):
    pass


# ---------------------------------------------------------------- minimal AXML parser
def _parse_axml(data: bytes) -> dict:
    """Extract package, versionName, sdk levels and uses-permission names from binary manifest."""
    if len(data) < 8 or struct.unpack_from("<H", data, 0)[0] != 0x0003:
        raise ApkError("AndroidManifest.xml is not binary AXML")
    pos = 8
    strings: list[str] = []
    res = {"package": None, "version_name": None, "min_sdk": None, "target_sdk": None, "permissions": []}

    def read_strings(base):
        n, style_n, flags, str_start = struct.unpack_from("<IIII", data, base + 8)
        utf8 = bool(flags & 0x100)
        offs = struct.unpack_from(f"<{n}I", data, base + 28)
        out = []
        sbase = base + str_start
        for o in offs:
            p = sbase + o
            if utf8:
                l = data[p]; p += 1
                if l & 0x80:
                    p += 1
                bl = data[p]; p += 1
                if bl & 0x80:
                    bl = ((bl & 0x7F) << 8) | data[p]; p += 1
                out.append(data[p:p + bl].decode("utf-8", "replace"))
            else:
                l = struct.unpack_from("<H", data, p)[0]; p += 2
                if l & 0x8000:
                    l = ((l & 0x7FFF) << 16) | struct.unpack_from("<H", data, p)[0]; p += 2
                out.append(data[p:p + l * 2].decode("utf-16-le", "replace"))
        return out

    while pos + 8 <= len(data):
        ctype, hsize, csize = struct.unpack_from("<HHI", data, pos)
        if csize < 8:
            break
        if ctype == 0x0001:
            strings = read_strings(pos)
        elif ctype == 0x0102:  # START_TAG
            name_i = struct.unpack_from("<i", data, pos + 20)[0]
            attr_start, attr_size, attr_count = struct.unpack_from("<HHH", data, pos + 24)
            tag = strings[name_i] if 0 <= name_i < len(strings) else ""
            base = pos + 16 + attr_start
            for a in range(attr_count):
                ap = base + a * attr_size
                an = struct.unpack_from("<i", data, ap + 4)[0]
                raw = struct.unpack_from("<i", data, ap + 8)[0]
                vtype = data[ap + 15]
                vdata = struct.unpack_from("<I", data, ap + 16)[0]
                aname = strings[an] if 0 <= an < len(strings) else ""
                val = strings[raw] if 0 <= raw < len(strings) else (vdata if vtype in (0x10, 0x11) else None)
                if tag == "manifest" and aname == "package":
                    res["package"] = val
                elif tag == "manifest" and aname == "versionName":
                    res["version_name"] = val
                elif tag == "uses-sdk" and aname == "minSdkVersion":
                    res["min_sdk"] = val
                elif tag == "uses-sdk" and aname == "targetSdkVersion":
                    res["target_sdk"] = val
                elif tag in ("uses-permission", "uses-permission-sdk-23") and aname == "name" and isinstance(val, str):
                    res["permissions"].append(val)
        pos += csize
    return res


def _androguard_parse(raw: bytes) -> dict | None:
    try:
        from androguard.core.apk import APK  # androguard >= 4
    except Exception:
        try:
            from androguard.core.bytecodes.apk import APK  # androguard 3.x
        except Exception:
            return None
    try:
        a = APK(raw, raw=True)
        return {"package": a.get_package(), "version_name": a.get_androidversion_name(),
                "min_sdk": a.get_min_sdk_version(), "target_sdk": a.get_target_sdk_version(),
                "permissions": list(a.get_permissions())}
    except Exception:
        return None


def _short(p: str) -> str:
    return p.rsplit(".", 1)[-1]


def analyze_apk(raw: bytes, filename: str = "upload.apk") -> dict:
    started = time.perf_counter()
    if len(raw) == 0:
        raise ApkError("Empty file")
    if len(raw) > MAX_BYTES:
        raise ApkError("File exceeds the 25 MB limit")
    sha = hashlib.sha256(raw).hexdigest()
    if not zipfile.is_zipfile(io.BytesIO(raw)):
        raise ApkError("Not a valid ZIP/APK archive")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = z.namelist()
        if "AndroidManifest.xml" not in names:
            raise ApkError("ZIP does not contain AndroidManifest.xml, so it is not an APK")
        total = sum(i.file_size for i in z.infolist())
        if total > 400 * 1024 * 1024:
            raise ApkError("Archive expands to an unsafe size (possible zip bomb)")
        manifest = z.read("AndroidManifest.xml")
        has_dex = any(n.endswith(".dex") for n in names)

    info = _androguard_parse(raw)
    parser = "androguard"
    if info is None:
        parser = "built-in AXML parser"
        try:
            info = _parse_axml(manifest)
        except (ApkError, struct.error, IndexError) as e:
            raise ApkError(f"Could not parse AndroidManifest.xml: {e}")
    perms = sorted({_short(p) for p in info["permissions"]})
    pset = set(perms)

    signals, highlighted = [], []
    def add(name, w, ev):
        signals.append({"source": "rule", "name": name, "weight": w, "evidence": ev})

    has_sms, has_overlay, has_inst = pset & SMS, pset & OVERLAY, pset & INSTALL
    if has_sms and has_overlay and has_inst:
        add("High-Risk Permission Profile: banking-trojan combo", 70,
            f"SMS ({', '.join(sorted(has_sms))}) + overlay/accessibility ({', '.join(sorted(has_overlay))}) + "
            f"install/contacts ({', '.join(sorted(has_inst))})")
        highlighted += sorted(has_sms | has_overlay | has_inst)
    else:
        if has_sms and has_overlay:
            add("High-Risk Permission Profile: SMS + overlay", 35, f"{', '.join(sorted(has_sms))} with {', '.join(sorted(has_overlay))}")
            highlighted += sorted(has_sms | has_overlay)
        elif has_sms:
            add("SMS access permission", 12, ", ".join(sorted(has_sms)))
            highlighted += sorted(has_sms)
        elif has_overlay:
            add("Overlay/accessibility permission", 15, ", ".join(sorted(has_overlay)))
            highlighted += sorted(has_overlay)
    for p, w in EXTRA.items():
        if p in pset:
            add(f"Sensitive permission {p}", w, f"{p} requested")
            highlighted.append(p)
    if len(pset) > 25:
        add("Very large permission list", 8, f"{len(pset)} permissions requested")
    if not has_dex:
        add("No classes.dex found", 5, "APK has no Dalvik bytecode (unusual)")
    if not signals:
        signals.append({"source": "rule", "name": "No high-risk permission profile", "weight": 0,
                        "evidence": f"{len(perms)} permissions, none in the flagged combinations"})

    score = max(0, min(100, sum(s["weight"] for s in signals)))
    category = "high_risk_permission_profile" if score >= 55 else ("suspicious_apk" if score >= 25 else "safe")
    res = build_result(
        scan_type="apk", score=score, category=category, confidence=0.9 if score >= 80 else 0.7, signals=signals,
        highlighted=list(dict.fromkeys(highlighted)),
        explanation=(f"Static manifest analysis of package {info['package']} scored {score}/100. "
                     + ("Its permission set matches the 'High-Risk Permission Profile' seen in Indian banking trojans spread via "
                        "WhatsApp APK files. " if score >= 55 else "") + "The app was not executed."),
        limitations=LIMITS, started=started)
    res["apk"] = {"filename": filename, "sha256": sha, "size_bytes": len(raw), "package_name": info["package"],
                  "version_name": info["version_name"], "min_sdk": info["min_sdk"], "target_sdk": info["target_sdk"],
                  "permissions": perms, "parser": parser}
    return res
