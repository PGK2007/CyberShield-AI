from pydantic import BaseModel

from .scan import ScanSummary


class TrendPoint(BaseModel):
    date: str
    total: int
    high_risk: int


class DashboardStats(BaseModel):
    total_scans: int
    critical_count: int
    high_count: int
    high_or_critical: int
    category_breakdown: dict[str, int]
    type_breakdown: dict[str, int]
    trend_7d: list[TrendPoint]
    recent_scans: list[ScanSummary]
    model_metrics: dict
