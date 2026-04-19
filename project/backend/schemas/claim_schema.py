"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ClaimBase(BaseModel):
    patient_id: str
    patient_name: Optional[str] = ""
    diagnosis: Optional[str] = ""
    procedure: Optional[str] = ""
    amount: Optional[float] = 0.0

class ClaimCreate(ClaimBase):
    pass

class ClaimOut(ClaimBase):
    id: int
    documents: Optional[str] = ""
    decision: str
    confidence: str
    reason: Optional[str] = ""
    status: str
    reviewer_action: Optional[str] = ""
    created_at: datetime

    class Config:
        from_attributes = True

class ReviewAction(BaseModel):
    action: str  # "APPROVE" or "REJECT"
    note: Optional[str] = ""
