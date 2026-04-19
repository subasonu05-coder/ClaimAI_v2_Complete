"""
AI Pipeline v2: OCR → NLP → RAG → Rules(policy-aware) → Explain
"""
import json, logging
from typing import List, Optional

from ai_engine.ocr     import extract_text_from_file
from ai_engine.nlp     import extract_entities
from ai_engine.rag     import query_policy
from ai_engine.rules   import apply_rules
from ai_engine.explain import generate_explanation

logger = logging.getLogger(__name__)


def run_pipeline(
    file_paths:        List[str],
    doc_types:         List[str],
    ehr_record:        Optional[dict],
    manual_diagnosis:  str = "",
    manual_procedure:  str = "",
    policy_obj=None,
) -> dict:
    # OCR
    combined_text = ""
    for fp in file_paths:
        combined_text += "\n" + extract_text_from_file(fp)

    # NLP
    extracted = extract_entities(combined_text)
    if manual_diagnosis and not extracted["diagnosis"]:
        extracted["diagnosis"] = manual_diagnosis
    if manual_procedure and not extracted["procedure"]:
        extracted["procedure"] = manual_procedure
    extracted["_raw_text"] = combined_text

    # RAG
    policy_clauses = query_policy(
        extracted.get("diagnosis", ""),
        extracted.get("procedure", "")
    )

    # Rules + XAI
    decision, confidence_pct, raw_reason, xai = apply_rules(
        extracted_data     = extracted,
        ehr_record         = ehr_record,
        uploaded_doc_types = doc_types,
        policy_clauses     = policy_clauses,
        policy_obj         = policy_obj,
    )

    # Explain
    explanation = generate_explanation(decision, raw_reason, extracted)
    clean_extracted = {k: v for k, v in extracted.items() if k != "_raw_text"}

    return {
        "decision":       decision,
        "confidence":     f"{confidence_pct}%",
        "reason":         explanation,
        "xai":            xai,
        "extracted_data": clean_extracted,
        "policy_clauses": policy_clauses,
    }
