"""
EHR Service: loads EHR.csv and provides lookup by patient ID.
The CSV uses 'patientunitstayid' as the primary key.
"""
import csv
import os
from typing import Optional, Dict

EHR_PATH = os.path.join(os.path.dirname(__file__), "..", "storage", "EHR.csv")

_ehr_cache: Dict[str, dict] = {}


def _load_ehr():
    """Load EHR CSV into memory once."""
    global _ehr_cache
    if _ehr_cache:
        return
    try:
        with open(EHR_PATH, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                pid = str(row.get("patientunitstayid", "")).strip()
                if pid:
                    _ehr_cache[pid] = row
    except FileNotFoundError:
        print(f"[EHR] WARNING: EHR.csv not found at {EHR_PATH}")


def get_patient_by_id(patient_id: str) -> Optional[dict]:
    """
    Look up a patient record by patientunitstayid.
    Returns a cleaned dict or None if not found.
    """
    _load_ehr()
    record = _ehr_cache.get(str(patient_id).strip())
    if not record:
        return None

    # Build a friendly summary from EHR fields
    return {
        "patient_id":        record.get("patientunitstayid", ""),
        "unique_pid":        record.get("uniquepid", ""),
        "gender":            record.get("gender", "Unknown"),
        "age":               record.get("age", "Unknown"),
        "ethnicity":         record.get("ethnicity", "Unknown"),
        "hospital_id":       record.get("hospitalid", ""),
        "ward_id":           record.get("wardid", ""),
        "admission_dx":      record.get("apacheadmissiondx", ""),   # diagnosis
        "admission_height":  record.get("admissionheight", ""),
        "admission_weight":  record.get("admissionweight", ""),
        "discharge_weight":  record.get("dischargeweight", ""),
        "unit_type":         record.get("unittype", ""),
        "admit_source":      record.get("unitadmitsource", ""),
        "discharge_location":record.get("hospitaldischargelocation", ""),
        "discharge_status":  record.get("hospitaldischargestatus", ""),
        "discharge_year":    record.get("hospitaldischargeyear", ""),
        "stay_type":         record.get("unitstaytype", ""),
        # Derived friendly name for display
        "patient_name": f"Patient-{record.get('uniquepid', patient_id)}",
    }


def list_all_patient_ids() -> list:
    """Return all patient IDs in the EHR dataset."""
    _load_ehr()
    return list(_ehr_cache.keys())
