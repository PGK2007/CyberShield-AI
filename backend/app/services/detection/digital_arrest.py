"""Dedicated Digital Arrest detector.

"Digital arrest" scams combine three elements: (1) an authority claim, (2) an accusation
(parcel/SIM/money-laundering), and (3) isolation + payment demand. Co-occurrence of these
elements is far more telling than any single keyword, so we score by element count.
"""
from __future__ import annotations

import re

from .rule_engine import AUTHORITY, COERCION, HARVEST, _find

ACCUSATION = re.compile(
    r"(parcel|courier|fedex|dhl|blue dart|contraband|mdma|drugs|narcotics|passport|money laundering|hawala|"
    r"terror funding|illegal activity|sim (?:was )?used|obscene calls|aadhaar is linked|case registered)", re.I)


def detect(text: str) -> dict | None:
    elems = {
        "authority": _find(AUTHORITY, text),
        "accusation": _find(ACCUSATION, text),
        "isolation_coercion": _find(COERCION, text),
        "payment_demand": _find(HARVEST, text),
    }
    present = [k for k, v in elems.items() if v]
    explicit = bool(re.search(r"digital arrest", text, re.I))
    if len(present) < 3 and not explicit:
        return None
    phrases = [p for v in elems.values() for p in v]
    weight = 15 * len(present) + (15 if explicit else 0)
    weight = min(weight, 60)
    return {
        "source": "rule",
        "name": "Digital Arrest pattern",
        "weight": weight,
        "evidence": f"{len(present)}/4 scam-script elements present ({', '.join(present)})"
                    + (" and the phrase 'digital arrest' appears" if explicit else ""),
        "phrases": phrases,
    }
