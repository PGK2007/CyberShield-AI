from fastapi import APIRouter

from . import auth, dashboard, intel, reports, scans

api_router = APIRouter(prefix="/api/v1")
for m in (auth, scans, dashboard, reports, intel):
    api_router.include_router(m.router)
