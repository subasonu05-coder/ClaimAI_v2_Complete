"""
Explain Module: Generates clear, human-readable explanations for claim decisions.
"""

TEMPLATES = {
    "APPROVED": [
        "✅ Your claim has been approved. {reason}",
        "✅ Claim approved successfully. {reason}",
    ],
    "REJECTED": [
        "❌ Your claim has been rejected. {reason}",
        "❌ Unfortunately, this claim cannot be processed. {reason}",
    ],
    "REVIEW": [
        "🔍 Your claim requires manual review by our insurance team. {reason}",
        "🔍 This claim has been flagged for human review. {reason}",
    ],
}


def generate_explanation(decision: str, raw_reason: str, extracted_data: dict) -> str:
    """
    Wraps the rule engine reason into a polished, user-friendly explanation.
    """
    procedure = extracted_data.get("procedure", "the requested procedure") or "the requested procedure"
    diagnosis = extracted_data.get("diagnosis", "the stated condition") or "the stated condition"
    name      = extracted_data.get("patient_name", "") or ""

    intro = f"Patient: {name}. " if name else ""
    context = f"Procedure: {procedure.title()}. Diagnosis: {diagnosis.title()}. "

    template = TEMPLATES.get(decision, TEMPLATES["REVIEW"])[0]
    explanation = template.format(reason=raw_reason)

    return intro + context + explanation
