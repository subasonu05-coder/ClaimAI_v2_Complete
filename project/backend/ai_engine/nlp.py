"""
NLP Module: Extracts structured fields from raw OCR text using spaCy + regex.
"""
import re
import logging

logger = logging.getLogger(__name__)

# Lazy-load spaCy model
_nlp = None

def _get_nlp():
    global _nlp
    if _nlp is None:
        try:
            import spacy
            _nlp = spacy.load("en_core_web_sm")
        except Exception as e:
            logger.warning(f"[NLP] spaCy model load failed: {e}")
            _nlp = None
    return _nlp


# Common medical procedure keywords for heuristic extraction
PROCEDURE_KEYWORDS = [
    "MRI", "CT scan", "X-ray", "surgery", "ablation", "endarterectomy",
    "angioplasty", "biopsy", "chemotherapy", "dialysis", "transplant",
    "appendectomy", "colonoscopy", "endoscopy", "ultrasound", "ECG",
    "echocardiogram", "stent", "bypass", "laparoscopy", "intubation"
]

DIAGNOSIS_KEYWORDS = [
    "hypertension", "diabetes", "infarction", "stroke", "cancer",
    "pneumonia", "sepsis", "fracture", "myocardial", "cardiac",
    "renal failure", "COPD", "asthma", "appendicitis", "hernia",
    "infection", "fever", "hemorrhage", "tumor", "arrhythmia"
]


def extract_entities(raw_text: str) -> dict:
    """
    Extract structured fields from OCR text.
    Returns: { patient_name, diagnosis, procedure, amount, date }
    """
    result = {
        "patient_name": "",
        "diagnosis": "",
        "procedure": "",
        "amount": "",
        "date": ""
    }

    if not raw_text:
        return result

    # ── spaCy NER ─────────────────────────────────────────────────────────
    nlp = _get_nlp()
    if nlp:
        try:
            doc = nlp(raw_text[:5000])  # limit for speed
            for ent in doc.ents:
                if ent.label_ == "PERSON" and not result["patient_name"]:
                    result["patient_name"] = ent.text.strip()
                elif ent.label_ == "DATE" and not result["date"]:
                    result["date"] = ent.text.strip()
                elif ent.label_ == "MONEY" and not result["amount"]:
                    result["amount"] = ent.text.strip()
        except Exception as e:
            logger.warning(f"[NLP] spaCy NER error: {e}")

    # ── Regex-based extraction (robust fallback) ───────────────────────────

    # Amount: look for $ or Rs or INR patterns
    amount_match = re.search(
        r"(?:total|amount|bill|charge|cost)[:\s]*[\$₹Rs\.]*\s*([\d,]+\.?\d*)",
        raw_text, re.IGNORECASE
    )
    if amount_match and not result["amount"]:
        result["amount"] = amount_match.group(1).replace(",", "")

    # Date: common formats
    date_match = re.search(
        r"\b(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}|\d{4}[\/\-]\d{2}[\/\-]\d{2})\b",
        raw_text
    )
    if date_match and not result["date"]:
        result["date"] = date_match.group(1)

    # Patient name: look for "Patient:" or "Name:" label
    name_match = re.search(
        r"(?:patient\s*name|patient|name)[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)",
        raw_text, re.IGNORECASE
    )
    if name_match and not result["patient_name"]:
        result["patient_name"] = name_match.group(1).strip()

    # Procedure: scan for known keywords
    found_procs = [kw for kw in PROCEDURE_KEYWORDS if kw.lower() in raw_text.lower()]
    if found_procs and not result["procedure"]:
        result["procedure"] = found_procs[0]

    # Diagnosis: scan for known keywords
    found_dx = [kw for kw in DIAGNOSIS_KEYWORDS if kw.lower() in raw_text.lower()]
    if found_dx and not result["diagnosis"]:
        result["diagnosis"] = found_dx[0]

    # Diagnosis label pattern
    dx_match = re.search(
        r"(?:diagnosis|dx|condition|impression)[:\s]+([^\n\.]+)",
        raw_text, re.IGNORECASE
    )
    if dx_match and not result["diagnosis"]:
        result["diagnosis"] = dx_match.group(1).strip()[:100]

    return result
