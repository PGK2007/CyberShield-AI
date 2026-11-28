from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_admin
from app.models.report import Report
from app.models.user import User
from app.schemas.report import ReportIn, ReportOut, ReviewIn
from app.services.intel.fingerprint import classify_query
from app.services.intel.store import record_intel
from app.services.privacy import mask_identifier

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("", response_model=list[ReportOut])
def list_reports(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = select(Report).order_by(Report.created_at.desc())
    if user.role != "admin":
        q = q.where(or_(Report.status == "approved", Report.user_id == user.id))
    return list(db.scalars(q))


@router.post("", response_model=ReportOut, status_code=201)
def create_report(body: ReportIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rep = Report(user_id=user.id, scam_type=body.scam_type, identifier_masked=mask_identifier(body.identifier),
                 description=body.description.strip(), status="pending")
    db.add(rep)
    db.commit()
    kind, value = classify_query(body.identifier)
    record_intel(db, source="report", kind="report", iocs=[(kind, value)], category=body.scam_type, risk=0)
    return rep


@router.patch("/{report_id}/review", response_model=ReportOut)
def review(report_id: int, body: ReviewIn, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    rep = db.get(Report, report_id)
    if not rep:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    rep.status, rep.reviewer_note = body.status, body.reviewer_note
    db.commit()
    return rep
