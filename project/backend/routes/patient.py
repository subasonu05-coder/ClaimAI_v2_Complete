"""
Patient Routes v2: View claim status + XAI explanation.
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database.db     import get_db
from database.models import Claim

router = APIRouter(prefix="/patient", tags=["Patient"])
STAGES = ["Submitted", "AI Review", "Approved", "Rejected", "Payment"]

def _stage_index(status: str) -> int:
    s = (status or "").strip().lower()
    for i, st in enumerate(STAGES):
        if st.lower() in s or s in st.lower():
            return i
    return 0

def _serialize(c: Claim) -> dict:
    xai = {}
    try:
        xai = json.loads(c.xai_explanation or "{}")
    except Exception:
        pass
    return {
        "id":          c.id,
        "claim_id":    c.id,
        "patient_id":  c.patient_id,
        "diagnosis":   c.diagnosis,
        "procedure":   c.procedure,
        "decision":    c.decision,
        "confidence":  c.confidence,
        "reason":      c.reason,
        "xai":         xai,
        "status":      c.status,
        "stage_index": _stage_index(c.status),
        "stages":      STAGES,
        "created_at":  c.created_at.isoformat() if c.created_at else "",
    }

@router.get("/claims/{patient_id}")
def get_patient_claims(patient_id: str, db: Session = Depends(get_db)):
    claims = db.query(Claim).filter(Claim.patient_id == patient_id)\
               .order_by(Claim.created_at.desc()).all()
    if not claims:
        raise HTTPException(404, "No claims found for this patient.")
    return {"success": True, "patient_id": patient_id, "claims": [_serialize(c) for c in claims]}

@router.get("/status/{claim_id}")
def get_claim_status(claim_id: int, db: Session = Depends(get_db)):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(404, "Claim not found.")
    return {"success": True, **_serialize(claim)}
