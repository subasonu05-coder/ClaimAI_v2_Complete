"""
Rule Engine v2: Policy-aware decision logic with XAI explanations.
Decision: APPROVED | REJECTED | REVIEW
"""
import logging
from typing import Tuple, Optional

logger = logging.getLogger(__name__)

DEFAULT_EXCLUDED = [
    "cosmetic", "plastic surgery", "liposuction", "botox",
    "experimental", "hair transplant", "ivf", "fertility"
]
DEFAULT_COVERED = [
    "mri", "ct scan", "x-ray", "xray", "surgery", "ablation", "endarterectomy",
    "angioplasty", "biopsy", "chemotherapy", "dialysis", "transplant",
    "appendectomy", "colonoscopy", "endoscopy", "ultrasound", "ecg",
    "echocardiogram", "stent", "bypass", "laparoscopy", "intubation",
    "cardiac", "carotid", "mapping", "anesthesia", "icu", "emergency"
]
DEFAULT_REQUIRED_DOCS = ["prescription", "bill", "lab_report"]


def apply_rules(
    extracted_data:     dict,
    ehr_record:         Optional[dict],
    uploaded_doc_types: list,
    policy_clauses:     str,
    policy_obj=None,
) -> Tuple[str, int, str, dict]:
    """Returns (decision, confidence_pct, reason_str, xai_dict)."""
    reasons           = []
    rejection_reasons = []
    review_reasons    = []
    confidence        = 50

    xai = {
        "identity_check":  {"status": "pending", "detail": ""},
        "document_check":  {"status": "pending", "detail": ""},
        "procedure_check": {"status": "pending", "detail": ""},
        "policy_match":    {"status": "pending", "detail": ""},
        "overall_decision":{"status": "pending", "detail": ""},
    }

    procedure = (extracted_data.get("procedure", "") or "").strip().lower()

    if policy_obj:
        covered_list  = [x.strip() for x in (policy_obj.covered_procedures  or "").split(",") if x.strip()]
        excluded_list = [x.strip() for x in (policy_obj.excluded_procedures or "").split(",") if x.strip()]
        required_docs = [x.strip() for x in (policy_obj.required_documents  or "").split(",") if x.strip()]
        policy_name   = policy_obj.policy_name
    else:
        covered_list  = DEFAULT_COVERED
        excluded_list = DEFAULT_EXCLUDED
        required_docs = DEFAULT_REQUIRED_DOCS
        policy_name   = "Standard Default Policy"

    # 1. Identity check
    if ehr_record is None:
        xai["identity_check"] = {"status": "warning", "detail": "No EHR record. Using manually entered patient details."}
        review_reasons.append("No EHR record found — manual patient details used.")
        confidence -= 10
    else:
        xai["identity_check"] = {"status": "pass", "detail": f"Patient verified: ID {ehr_record.get('patient_id')}, {ehr_record.get('gender')}, age {ehr_record.get('age')}."}
        confidence += 15
        reasons.append("Patient identity verified via EHR.")
        if ehr_record.get("discharge_status", "").lower() == "expired":
            xai["identity_check"]["status"] = "fail"
            rejection_reasons.append("EHR shows patient discharge status as Expired.")
            confidence -= 20

    # 2. Document check
    doc_types_lower = [d.lower() for d in uploaded_doc_types]
    missing_docs    = [r for r in required_docs if not any(r in d for d in doc_types_lower)]

    if not uploaded_doc_types:
        xai["document_check"] = {"status": "fail", "detail": "No documents uploaded."}
        rejection_reasons.append("No documents were uploaded.")
        confidence -= 25
    elif missing_docs:
        critical = [m for m in missing_docs if m in ("prescription", "discharge")]
        if critical:
            xai["document_check"] = {"status": "fail", "detail": f"Missing critical documents: {', '.join(missing_docs)}."}
            rejection_reasons.append(f"Missing critical documents: {', '.join(missing_docs)}.")
            confidence -= 20
        else:
            xai["document_check"] = {"status": "warning", "detail": f"Incomplete docs. Missing: {', '.join(missing_docs)}."}
            review_reasons.append(f"Incomplete documentation — missing: {', '.join(missing_docs)}.")
            confidence -= 10
    else:
        xai["document_check"] = {"status": "pass", "detail": f"All required documents present: {', '.join(uploaded_doc_types)}."}
        confidence += 15
        reasons.append("All required documents are present.")

    # 3. Procedure check
    if procedure:
        is_excluded = any(excl in procedure for excl in excluded_list)
        is_covered  = any(cov  in procedure for cov  in covered_list)
        if is_excluded:
            xai["procedure_check"] = {"status": "fail", "detail": f"'{procedure}' is excluded under {policy_name}."}
            rejection_reasons.append(f"Procedure '{procedure}' is excluded under policy.")
            confidence -= 25
        elif is_covered:
            xai["procedure_check"] = {"status": "pass", "detail": f"'{procedure}' is covered under {policy_name}."}
            confidence += 15
            reasons.append(f"Procedure '{procedure}' is covered.")
        else:
            xai["procedure_check"] = {"status": "warning", "detail": f"'{procedure}' coverage unclear under {policy_name}."}
            review_reasons.append(f"Procedure '{procedure}' requires manual review.")
            confidence -= 5
    else:
        xai["procedure_check"] = {"status": "warning", "detail": "No procedure identified from documents."}
        review_reasons.append("No procedure could be identified from uploaded documents.")
        confidence -= 10

    # 4. Policy clause match
    if policy_clauses and len(policy_clauses) > 20:
        xai["policy_match"] = {"status": "pass", "detail": f"Matched policy clauses: {policy_clauses[:120]}..."}
        confidence += 5
    else:
        xai["policy_match"] = {"status": "warning", "detail": "No specific policy clauses matched."}

    if len(extracted_data.get("_raw_text", "")) < 50:
        review_reasons.append("Documents appear unreadable or contain very little text.")
        confidence -= 15

    confidence = max(5, min(100, confidence))

    if rejection_reasons:
        decision = "REJECTED"
        reason   = "Rejected because: " + "; ".join(rejection_reasons)
        if reasons: reason += ". Note: " + "; ".join(reasons)
        xai["overall_decision"] = {"status": "rejected", "detail": reason}
    elif review_reasons:
        decision = "REVIEW"
        reason   = "Under review because: " + "; ".join(review_reasons)
        if reasons: reason += ". Positive: " + "; ".join(reasons)
        xai["overall_decision"] = {"status": "review", "detail": reason}
    else:
        decision = "APPROVED"
        reason   = "Approved because: " + "; ".join(reasons)
        xai["overall_decision"] = {"status": "approved", "detail": reason}

    logger.info(f"[RULES] {decision} @ {confidence}%")
    return decision, confidence, reason, xai
