"""
Claim Service: Helper functions for claim CRUD operations.
"""
import json
from sqlalchemy.orm import Session
from database.models import Claim


def get_claim_by_id(db: Session, claim_id: int):
    return db.query(Claim).filter(Claim.id == claim_id).first()


def get_claims_by_patient(db: Session, patient_id: str):
    return (
        db.query(Claim)
        .filter(Claim.patient_id == patient_id)
        .order_by(Claim.created_at.desc())
        .all()
    )


def get_all_claims(db: Session):
    return db.query(Claim).order_by(Claim.created_at.desc()).all()


def serialize_claim(claim: Claim) -> dict:
    """Convert a Claim ORM object to a JSON-serialisable dict."""
    return {
        "id":              claim.id,
        "patient_id":      claim.patient_id,
        "patient_name":    claim.patient_name,
        "diagnosis":       claim.diagnosis,
        "procedure":       claim.procedure,
        "amount":          claim.amount,
        "documents":       claim.documents,
        "decision":        claim.decision,
        "confidence":      claim.confidence,
        "reason":          claim.reason,
        "extracted_data":  json.loads(claim.extracted_data or "{}"),
        "policy_clauses":  claim.policy_clauses,
        "status":          claim.status,
        "reviewer_action": claim.reviewer_action,
        "created_at":      claim.created_at.isoformat() if claim.created_at else None,
    }
