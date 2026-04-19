"""
Policy Routes: Insurers can create, list, and update insurance policies.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from database.db     import get_db
from database.models import Policy

router = APIRouter(prefix="/policy", tags=["Policy"])


class PolicyCreate(BaseModel):
    policy_name:         str
    insurance_id:        str
    covered_procedures:  str          # comma-separated
    excluded_procedures: Optional[str] = ""
    required_documents:  str          # comma-separated
    max_amount:          Optional[float] = 0.0


@router.post("/create")
def create_policy(data: PolicyCreate, db: Session = Depends(get_db)):
    policy = Policy(
        policy_name         = data.policy_name,
        insurance_id        = data.insurance_id,
        covered_procedures  = data.covered_procedures.lower(),
        excluded_procedures = (data.excluded_procedures or "").lower(),
        required_documents  = data.required_documents.lower(),
        max_amount          = data.max_amount or 0.0,
        active              = True,
    )
    db.add(policy)
    db.commit()
    db.refresh(policy)
    return {"success": True, "policy_id": policy.id, "policy": _serialize(policy)}


@router.get("/list")
def list_policies(insurance_id: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Policy)
    if insurance_id:
        q = q.filter(Policy.insurance_id == insurance_id)
    policies = q.order_by(Policy.created_at.desc()).all()
    return {"success": True, "policies": [_serialize(p) for p in policies]}


@router.delete("/{policy_id}")
def delete_policy(policy_id: int, db: Session = Depends(get_db)):
    p = db.query(Policy).filter(Policy.id == policy_id).first()
    if not p:
        raise HTTPException(404, "Policy not found")
    p.active = False
    db.commit()
    return {"success": True}


def _serialize(p: Policy) -> dict:
    return {
        "id":                   p.id,
        "policy_name":          p.policy_name,
        "insurance_id":         p.insurance_id,
        "covered_procedures":   p.covered_procedures,
        "excluded_procedures":  p.excluded_procedures,
        "required_documents":   p.required_documents,
        "max_amount":           p.max_amount,
        "active":               p.active,
        "created_at":           p.created_at.isoformat() if p.created_at else "",
    }
