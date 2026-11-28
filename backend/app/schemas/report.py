from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ScamType = Literal["digital_arrest", "phishing_upi_scam", "fake_customer_care", "malicious_apk", "job_task_fraud",
                   "sim_swap", "other"]


class ReportIn(BaseModel):
    scam_type: ScamType
    identifier: str = Field(min_length=3, max_length=255, description="Phone number, UPI ID or URL used by the scammer")
    description: str = Field(min_length=10, max_length=2000)


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    scam_type: str
    identifier_masked: str
    description: str
    status: str
    reviewer_note: str
    created_at: datetime


class ReviewIn(BaseModel):
    status: Literal["approved", "rejected"]
    reviewer_note: str = Field(default="", max_length=500)
