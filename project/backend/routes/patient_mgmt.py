"""
Patient Routes: Upsert patient records (create or update — no duplicates).
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from database.db      import get_db
from database.models  import Patient
from services.ehr_service import get_patient_by_id

router = APIRouter(prefix="/patients", tags=["Patients"])


class PatientUpsert(BaseModel):
    patient_id: str
    name:       Optional[str] = ""
    age:        Optional[str] = ""
    gender:     Optional[str] = ""
    diagnosis:  Optional[str] = ""
    phone:      Optional[str] = ""
    address:    Optional[str] = ""
    ehr_id:     Optional[str] = ""


@router.post("/upsert")
def upsert_patient(data: PatientUpsert, db: Session = Depends(get_db)):
    """Create or update a patient record — never duplicates."""
    existing = db.query(Patient).filter(Patient.patient_id == data.patient_id.strip()).first()
    if existing:
        # Update only provided fields
        if data.name:      existing.name      = data.name
        if data.age:       existing.age       = data.age
        if data.gender:    existing.gender    = data.gender
        if data.diagnosis: existing.diagnosis = data.diagnosis
        if data.phone:     existing.phone     = data.phone
        if data.address:   existing.address   = data.address
        if data.ehr_id:    existing.ehr_id    = data.ehr_id
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return {"success": True, "action": "updated", "patient": _serialize(existing)}
    else:
        patient = Patient(
            patient_id = data.patient_id.strip(),
            name       = data.name or "",
            age        = data.age or "",
            gender     = data.gender or "",
            diagnosis  = data.diagnosis or "",
            phone      = data.phone or "",
            address    = data.address or "",
            ehr_id     = data.ehr_id or "",
        )
        db.add(patient)
        db.commit()
        db.refresh(patient)
        return {"success": True, "action": "created", "patient": _serialize(patient)}


@router.get("/{patient_id}")
def get_patient(patient_id: str, db: Session = Depends(get_db)):
    """Get patient from local DB; if not found, try EHR CSV."""
    p = db.query(Patient).filter(Patient.patient_id == patient_id.strip()).first()
    if p:
        return {"success": True, "source": "database", "patient": _serialize(p)}

    # Fallback to EHR CSV
    ehr = get_patient_by_id(patient_id)
    if ehr:
        return {"success": True, "source": "ehr", "patient": {
            "patient_id": ehr["patient_id"],
            "name":       ehr["patient_name"],
            "age":        ehr["age"],
            "gender":     ehr["gender"],
            "diagnosis":  ehr["admission_dx"],
            "ehr_id":     ehr["patient_id"],
        }}

    raise HTTPException(404, f"Patient '{patient_id}' not found.")


def _serialize(p: Patient) -> dict:
    return {
        "patient_id": p.patient_id,
        "name":       p.name,
        "age":        p.age,
        "gender":     p.gender,
        "diagnosis":  p.diagnosis,
        "phone":      p.phone,
        "address":    p.address,
        "ehr_id":     p.ehr_id,
    }
