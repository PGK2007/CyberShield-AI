from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class MessageIn(BaseModel):
    text: str = Field(min_length=5, max_length=5000)


class UrlIn(BaseModel):
    url: str = Field(min_length=3, max_length=2048)


class Signal(BaseModel):
    source: str
    name: str
    weight: float
    evidence: str


class ScanResult(BaseModel):
    model_config = ConfigDict(extra="allow")
    scan_id: str
    scan_type: str
    risk_score: int
    risk_level: str
    category: str
    confidence: float
    analysis_time_ms: float
    model_version: str
    signals: list[Signal]
    highlighted_phrases: list[str]
    explanation: str
    recommended_actions: list[str]
    limitations: str
    plain_language_summary: str | None = None
    apk: dict[str, Any] | None = None
    saved: bool = False
    campaign: dict[str, Any] | None = None


class ScanSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    scan_type: str
    input_preview: str
    risk_score: int
    risk_level: str
    category: str
    created_at: datetime


class ScanDetail(ScanSummary):
    result: dict[str, Any]
