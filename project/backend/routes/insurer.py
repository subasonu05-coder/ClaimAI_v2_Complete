"""
Insurance Reviewer Routes v2: Claims dashboard, manual review, stats.
"""
import json, logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.db     import get_db
from database.models import Claim
from schemas.claim_schema import ReviewAction

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/insurer", tags=["Insurer"])


def _serialize(c: Claim) -> dict:
    xai = {}
    try:
        xai = json.loads(c.xai_explanation or "{}")
    except Exception:
        pass
    return {
        "id":              c.id,
        "patient_id":      c.patient_id,
        "patient_name":    c.patient_name,
        "diagnosis":       c.diagnosis,
        "procedure":       c.procedure,
        "amount":          c.amount,
        "decision":        c.decision,
        "confidence":      c.confidence,
        "reason":          c.reason,
        "xai":             xai,
        "status":          c.status,
        "reviewer_action": c.reviewer_action,
        "documents":       c.documents,
        "hospital_id":     c.hospital_id,
        "has_ehr":         c.has_ehr,
        "created_at":      c.created_at.isoformat() if c.created_at else "",
    }


@router.get("/claims")
def list_claims(db: Session = Depends(get_db)):
    claims = db.query(Claim).order_by(Claim.created_at.desc()).all()
    return {"success": True, "total": len(claims), "claims": [_serialize(c) for c in claims]}


@router.post("/review/{claim_id}")
def review_claim(claim_id: int, action: ReviewAction, db: Session = Depends(get_db)):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(404, "Claim not found.")
    act = action.action.upper()
    if act not in ("APPROVE", "REJECT"):
        raise HTTPException(400, "Action must be APPROVE or REJECT.")
    claim.reviewer_action = act
    claim.decision        = "APPROVED" if act == "APPROVE" else "REJECTED"
    claim.status          = "Approved" if act == "APPROVE" else "Rejected"
    if action.note:
        claim.reason = f"[Manual Override by Reviewer] {action.note} | Original AI: {claim.reason}"
    claim.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(claim)
    return {"success": True, "claim_id": claim.id, "new_decision": claim.decision}


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    total    = db.query(Claim).count()
    approved = db.query(Claim).filter(Claim.decision == "APPROVED").count()
    rejected = db.query(Claim).filter(Claim.decision == "REJECTED").count()
    review   = db.query(Claim).filter(Claim.decision == "REVIEW").count()
    return {"total": total, "approved": approved, "rejected": rejected, "review": review}
