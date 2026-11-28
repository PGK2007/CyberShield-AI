from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.limiter import limiter
from app.core.security import get_current_user, get_optional_user
from app.models.scan import ScanRecord
from app.models.user import User
from app.schemas.scan import MessageIn, ScanDetail, ScanResult, ScanSummary, UrlIn
from app.services.detection.apk_analyzer import MAX_BYTES, ApkError, analyze_apk
from app.services.detection.digital_arrest import detect as da_detect
from app.services.detection.rule_engine import run_rules
from app.services.detection.scorer import score_message
from app.services.detection.url_analyzer import analyze_url
from app.services.ml import predictor
from app.services.intel.fingerprint import extract_iocs
from app.services.intel.store import MIN_RISK, record_intel
from app.services.privacy import mask_preview, sha256

router = APIRouter(prefix="/scans", tags=["scans"])


def _persist(db: Session, user: User | None, result: dict, preview: str, input_hash: str) -> bool:
    if user is None:
        return False
    db.add(ScanRecord(id=result["scan_id"], user_id=user.id, scan_type=result["scan_type"], input_preview=preview,
                      input_hash=input_hash, risk_score=result["risk_score"], risk_level=result["risk_level"],
                      category=result["category"], result_json=result))
    db.commit()
    return True


@router.post("/message", response_model=ScanResult)
@limiter.limit("30/minute")
def scan_message(request: Request, body: MessageIn, db: Session = Depends(get_db),
                 user: User | None = Depends(get_optional_user)):
    text = body.text.strip()
    result = score_message(text, predictor.predict(text), run_rules(text), da_detect(text))
    result["saved"] = _persist(db, user, result, mask_preview(text), sha256(text))
    if result["risk_score"] >= MIN_RISK:
        result["campaign"] = record_intel(db, source="scan", kind="message", text=text, category=result["category"], risk=result["risk_score"])
    return result


@router.post("/url", response_model=ScanResult)
@limiter.limit("30/minute")
def scan_url(request: Request, body: UrlIn, db: Session = Depends(get_db),
             user: User | None = Depends(get_optional_user)):
    result = analyze_url(body.url)
    result["saved"] = _persist(db, user, result, body.url.strip()[:120], sha256(body.url.strip()))
    if result["risk_score"] >= MIN_RISK:
        record_intel(db, source="scan", kind="url", iocs=extract_iocs(body.url), category=result["category"], risk=result["risk_score"])
    return result


@router.post("/apk", response_model=ScanResult)
@limiter.limit("10/minute")
def scan_apk(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db),
             user: User | None = Depends(get_optional_user)):
    raw = file.file.read(MAX_BYTES + 1)  # bytes only; never executed
    try:
        result = analyze_apk(raw, file.filename or "upload.apk")
    except ApkError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))
    a = result["apk"]
    result["saved"] = _persist(db, user, result, f"{a['filename']} ({a['package_name']})"[:120], a["sha256"])
    if result["risk_score"] >= MIN_RISK:
        record_intel(db, source="scan", kind="apk", iocs=[("apk", a["sha256"])], category=result["category"], risk=result["risk_score"])
    return result


@router.get("/history", response_model=list[ScanSummary])
def history(limit: int = 100, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = select(ScanRecord).where(ScanRecord.user_id == user.id).order_by(ScanRecord.created_at.desc()).limit(min(limit, 500))
    return list(db.scalars(q))


def _own(db: Session, user: User, scan_id: str) -> ScanRecord:
    rec = db.get(ScanRecord, scan_id)
    if not rec or rec.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found")
    return rec


@router.get("/{scan_id}", response_model=ScanDetail)
def get_scan(scan_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rec = _own(db, user, scan_id)
    return ScanDetail(**ScanSummary.model_validate(rec).model_dump(), result=rec.result_json)


@router.delete("/{scan_id}", status_code=204)
def delete_scan(scan_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(_own(db, user, scan_id))
    db.commit()
