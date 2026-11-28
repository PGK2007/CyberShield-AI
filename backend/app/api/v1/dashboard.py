from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.scan import ScanRecord
from app.models.user import User
from app.schemas.dashboard import DashboardStats, TrendPoint
from app.schemas.scan import ScanSummary
from app.services.ml import predictor

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
def stats(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = list(db.scalars(select(ScanRecord).where(ScanRecord.user_id == user.id).order_by(ScanRecord.created_at.desc())))
    today = datetime.now(timezone.utc).date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    total, high = Counter(), Counter()
    for r in rows:
        d = r.created_at.astimezone(timezone.utc).date() if r.created_at.tzinfo else r.created_at.date()
        total[d] += 1
        if r.risk_level in ("High", "Critical"):
            high[d] += 1
    return DashboardStats(
        total_scans=len(rows),
        critical_count=sum(r.risk_level == "Critical" for r in rows),
        high_count=sum(r.risk_level == "High" for r in rows),
        high_or_critical=sum(r.risk_level in ("High", "Critical") for r in rows),
        category_breakdown=dict(Counter(r.category for r in rows)),
        type_breakdown=dict(Counter(r.scan_type for r in rows)),
        trend_7d=[TrendPoint(date=d.isoformat(), total=total[d], high_risk=high[d]) for d in days],
        recent_scans=[ScanSummary.model_validate(r) for r in rows[:5]],
        model_metrics=predictor.load_metrics(),
    )
