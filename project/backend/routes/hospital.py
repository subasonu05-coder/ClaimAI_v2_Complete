"""
Hospital Routes v2: Upsert patients, submit claims (with or without EHR).
"""
import os, json, shutil, logging
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from database.db        import get_db
from database.models    import Claim, Patient, Policy
from services.ehr_service import get_patient_by_id
from ai_engine.pipeline import run_pipeline

logger    = logging.getLogger(__name__)
router    = APIRouter(prefix="/hospital", tags=["Hospital"])
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "storage", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.get("/patient/{patient_id}")
def get_patient(patient_id: str, db: Session = Depends(get_db)):
    """Try local DB first, then EHR CSV."""
    p = db.query(Patient).filter(Patient.patient_id == patient_id.strip()).first()
    if p:
        return {"success": True, "source": "database", "patient": {
            "patient_id": p.patient_id, "name": p.name, "age": p.age,
            "gender": p.gender, "diagnosis": p.diagnosis,
        }}
    ehr = get_patient_by_id(patient_id)
    if ehr:
        return {"success": True, "source": "ehr", "patient": {
            "patient_id":  ehr["patient_id"],
            "name":        ehr["patient_name"],
            "age":         ehr["age"],
            "gender":      ehr["gender"],
            "diagnosis":   ehr["admission_dx"],
            "admission_dx": ehr["admission_dx"],
            "unit_type":   ehr["unit_type"],
            "discharge_location": ehr["discharge_location"],
            "discharge_status":   ehr["discharge_status"],
        }}
    raise HTTPException(404, f"Patient '{patient_id}' not found.")


@router.post("/submit-claim")
async def submit_claim(
    patient_id:       str            = Form(...),
    patient_name:     Optional[str]  = Form(""),
    patient_age:      Optional[str]  = Form(""),
    patient_gender:   Optional[str]  = Form(""),
    diagnosis:        Optional[str]  = Form(""),
    procedure:        Optional[str]  = Form(""),
    amount:           Optional[str]  = Form("0"),
    doc_types:        Optional[str]  = Form(""),
    hospital_id:      Optional[str]  = Form(""),
    use_ehr:          Optional[str]  = Form("false"),
    files:            List[UploadFile] = File(default=[]),
    db:               Session        = Depends(get_db),
):
    # 1. Upsert patient (no duplicates)
    existing = db.query(Patient).filter(Patient.patient_id == patient_id.strip()).first()
    if existing:
        if patient_name:  existing.name      = patient_name
        if patient_age:   existing.age       = patient_age
        if patient_gender:existing.gender    = patient_gender
        if diagnosis:     existing.diagnosis = diagnosis
        existing.updated_at = datetime.utcnow()
        db.commit()
    else:
        ehr = get_patient_by_id(patient_id) if use_ehr == "true" else None
        db.add(Patient(
            patient_id = patient_id.strip(),
            name       = patient_name or (ehr["patient_name"] if ehr else ""),
            age        = patient_age  or (ehr["age"] if ehr else ""),
            gender     = patient_gender or (ehr["gender"] if ehr else ""),
            diagnosis  = diagnosis or (ehr["admission_dx"] if ehr else ""),
            ehr_id     = patient_id if use_ehr == "true" else "",
        ))
        db.commit()

    # 2. EHR record for AI
    ehr_record = get_patient_by_id(patient_id) if use_ehr == "true" else None

    # 3. Save files
    saved_paths = []
    saved_types = [t.strip() for t in (doc_types or "").split(",") if t.strip()]
    for i, upload in enumerate(files):
        if upload.filename:
            safe = f"{patient_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{i}_{upload.filename}"
            dest = os.path.join(UPLOAD_DIR, safe)
            with open(dest, "wb") as f:
                shutil.copyfileobj(upload.file, f)
            saved_paths.append(dest)

    # 4. Pick best matching policy
    policy_obj = db.query(Policy).filter(Policy.active == True).first()

    # 5. Run AI pipeline
    try:
        result = run_pipeline(
            file_paths       = saved_paths,
            doc_types        = saved_types,
            ehr_record       = ehr_record,
            manual_diagnosis = diagnosis or "",
            manual_procedure = procedure or "",
            policy_obj       = policy_obj,
        )
    except Exception as e:
        logger.error(f"Pipeline error: {e}")
        result = {
            "decision": "REVIEW", "confidence": "0%",
            "reason": f"AI pipeline error: {e}",
            "xai": {}, "extracted_data": {}, "policy_clauses": "",
        }

    # 6. Save claim
    extracted = result.get("extracted_data", {})
    p_record  = db.query(Patient).filter(Patient.patient_id == patient_id.strip()).first()
    claim = Claim(
        patient_id      = patient_id,
        patient_name    = p_record.name if p_record else (extracted.get("patient_name") or patient_name or ""),
        diagnosis       = extracted.get("diagnosis") or diagnosis or "",
        procedure       = extracted.get("procedure") or procedure or "",
        amount          = float(amount or 0),
        documents       = ",".join(saved_types),
        decision        = result["decision"],
        confidence      = result["confidence"],
        reason          = result["reason"],
        xai_explanation = json.dumps(result.get("xai", {})),
        extracted_data  = json.dumps(extracted),
        policy_clauses  = result.get("policy_clauses", ""),
        policy_id       = policy_obj.id if policy_obj else None,
        status          = "AI Review" if result["decision"] == "REVIEW" else result["decision"].title(),
        hospital_id     = hospital_id or "",
        has_ehr         = (use_ehr == "true"),
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)

    return {"success": True, "claim_id": claim.id, "result": result}


@router.get("/claim/{claim_id}")
def get_claim(claim_id: int, db: Session = Depends(get_db)):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(404, "Claim not found.")
    return claim
