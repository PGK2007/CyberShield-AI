"""Database glue for the threat-intelligence layer (Scam Campaign Radar)."""
from __future__ import annotations

import uuid
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.intel import IntelEvent, IntelIdentifier
from .fingerprint import (assign_campaign, classify_query, extract_iocs, fingerprint, india_rules, ioc_hash, mask_ioc)

MIN_RISK = 25  # only suspicious-or-worse scans enter the radar


def aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def now() -> datetime:
    return datetime.now(timezone.utc)


def _label(category: str, skeleton: str) -> str:
    words = " ".join(skeleton.split()[:9])
    return f"{category.replace('_', ' ').title()}: “{words}…”" if words else category.replace("_", " ").title()


def campaign_summary(db: Session, cid: str) -> dict:
    ev = list(db.scalars(select(IntelEvent).where(IntelEvent.campaign_id == cid).order_by(IntelEvent.created_at)))
    t = now()
    return {"id": cid, "label": _label(ev[-1].category, ev[-1].skeleton) if ev else cid, "sightings": len(ev),
            "sightings_24h": sum(aware(e.created_at) >= t - timedelta(hours=24) for e in ev),
            "first_seen": aware(ev[0].created_at).isoformat() if ev else None,
            "last_seen": aware(ev[-1].created_at).isoformat() if ev else None}


def record_intel(db: Session, *, source: str, kind: str, text: str | None = None, iocs: list[tuple[str, str]] | None = None,
                 category: str = "", risk: int = 0, created_at: datetime | None = None) -> dict | None:
    """Store a sighting. Returns the campaign summary (message scans) or None."""
    sig = skel = cid = None
    found = list(iocs or [])
    if text:
        skel, sig = fingerprint(text)
        rows = db.execute(select(IntelEvent.campaign_id, IntelEvent.signature)
                          .where(IntelEvent.campaign_id.is_not(None)).order_by(IntelEvent.created_at.desc()).limit(3000)).all()
        cid = assign_campaign(sig, [(r[0], r[1]) for r in rows if r[1]]) or uuid.uuid4().hex[:8]
        found += extract_iocs(text)
    ev = IntelEvent(source=source, kind=kind, campaign_id=cid, signature=sig, skeleton=(skel or "")[:200],
                    category=category, risk_score=risk, created_at=created_at or now())
    db.add(ev)
    db.flush()
    for k, v in dict.fromkeys(found):
        db.add(IntelIdentifier(event_id=ev.id, type=k, value_hash=ioc_hash(k, v), value_masked=mask_ioc(k, v),
                               created_at=ev.created_at))
    db.commit()
    return campaign_summary(db, cid) if cid else None


def list_campaigns(db: Session, days: int = 14) -> dict:
    t = now()
    since = t - timedelta(days=days)
    ev = [e for e in db.scalars(select(IntelEvent).where(IntelEvent.campaign_id.is_not(None)).order_by(IntelEvent.created_at))
          if aware(e.created_at) >= since]
    ids = defaultdict(list)
    for e in db.scalars(select(IntelIdentifier).where(IntelIdentifier.event_id.in_([e.id for e in ev] or [0]))):
        ids[e.event_id].append(e)
    by: dict[str, list[IntelEvent]] = defaultdict(list)
    for e in ev:
        by[e.campaign_id].append(e)
    out = []
    today = t.date()
    for cid, es in by.items():
        trend = Counter(aware(e.created_at).date() for e in es)
        idc = Counter((i.type, i.value_hash, i.value_masked) for e in es for i in ids[e.id])
        last48 = sum(aware(e.created_at) >= t - timedelta(hours=48) for e in es)
        out.append({
            "id": cid, "label": _label(es[-1].category, es[-1].skeleton), "category": es[-1].category,
            "sightings": len(es), "sightings_48h": last48, "emerging": last48 >= 3 and last48 * 2 >= len(es),
            "avg_risk": round(sum(e.risk_score for e in es) / len(es)),
            "first_seen": aware(es[0].created_at).isoformat(), "last_seen": aware(es[-1].created_at).isoformat(),
            "skeleton": es[-1].skeleton,
            "trend": [trend[today - timedelta(days=i)] for i in range(6, -1, -1)],
            "identifiers": [{"type": k[0], "masked": k[2], "count": n, "hash": k[1][:10]} for k, n in idc.most_common(6)],
        })
    out.sort(key=lambda c: (not c["emerging"], -c["sightings_48h"], -c["sightings"]))
    return {"campaigns": out, "stats": {"campaigns": len(out), "emerging": sum(c["emerging"] for c in out),
                                         "sightings": sum(c["sightings"] for c in out),
                                         "identifiers": len({i["hash"] for c in out for i in c["identifiers"]})}}


def lookup(db: Session, q: str) -> dict:
    kind, value = classify_query(q)
    h = ioc_hash(kind, value)
    rows = list(db.scalars(select(IntelIdentifier).where(IntelIdentifier.value_hash == h)))
    evs = list(db.scalars(select(IntelEvent).where(IntelEvent.id.in_([r.event_id for r in rows] or [0])).order_by(IntelEvent.created_at)))
    cids = list(dict.fromkeys(e.campaign_id for e in evs if e.campaign_id))
    reports = sum(e.source == "report" for e in evs)
    n = len(evs)
    verdict = ({"level": "Known", "title": f"Seen {n} times across this platform's scans and reports"} if n >= 3 else
               {"level": "Reported", "title": f"Seen {n} time(s) on this platform"} if n else
               {"level": "Unknown", "title": "Not seen on this platform yet"})
    return {"type": kind, "masked": mask_ioc(kind, value), "sightings": n, "reports": reports,
            "campaigns": [campaign_summary(db, c) for c in cids[:5]],
            "first_seen": aware(evs[0].created_at).isoformat() if evs else None,
            "last_seen": aware(evs[-1].created_at).isoformat() if evs else None,
            "rule_findings": india_rules(kind, value), "verdict": verdict,
            "note": "Absence from this index is not proof of safety. It only knows what users here scanned or reported."}


def graph(db: Session, days: int = 14, max_campaigns: int = 8) -> dict:
    data = list_campaigns(db, days)["campaigns"][:max_campaigns]
    cnodes = [{"id": c["id"], "label": c["label"][:42], "sightings": c["sightings"], "emerging": c["emerging"]} for c in data]
    inodes: dict[str, dict] = {}
    links = []
    for c in data:
        for i in c["identifiers"]:
            n = inodes.setdefault(i["hash"], {"id": i["hash"], "type": i["type"], "masked": i["masked"], "degree": 0})
            n["degree"] += 1
            links.append({"campaign": c["id"], "identifier": i["hash"], "count": i["count"]})
    return {"campaigns": cnodes, "identifiers": sorted(inodes.values(), key=lambda n: -n["degree"])[:24],
            "links": [l for l in links if l["identifier"] in {n["id"] for n in sorted(inodes.values(), key=lambda n: -n["degree"])[:24]}]}
