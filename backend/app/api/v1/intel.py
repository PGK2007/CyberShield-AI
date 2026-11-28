from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.limiter import limiter
from app.services.intel import store

router = APIRouter(prefix="/intel", tags=["intel"])


@router.get("/campaigns")
@limiter.limit("60/minute")
def campaigns(request: Request, days: int = Query(14, ge=1, le=90), db: Session = Depends(get_db)):
    return store.list_campaigns(db, days)


@router.get("/lookup")
@limiter.limit("30/minute")
def lookup(request: Request, q: str = Query(..., min_length=3, max_length=300), db: Session = Depends(get_db)):
    return store.lookup(db, q)


@router.get("/graph")
@limiter.limit("60/minute")
def graph(request: Request, days: int = Query(14, ge=1, le=90), db: Session = Depends(get_db)):
    return store.graph(db, days)
