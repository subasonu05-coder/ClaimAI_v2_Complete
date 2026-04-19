"""
Chatbot Route: Rule-based context-aware chatbot for claim queries,
policy questions, and upload guidance.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database.db     import get_db
from database.models import Claim, Policy

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])


class ChatMessage(BaseModel):
    message: str
    user_id: str = ""
    role:    str = ""   # patient / hospital / insurer


GREETINGS = ["hi", "hello", "hey", "good morning", "good afternoon", "good evening"]

POLICY_KEYWORDS    = ["policy", "policies", "covered", "coverage", "excluded", "documents required"]
STATUS_KEYWORDS    = ["status", "claim status", "my claim", "approved", "rejected", "review"]
UPLOAD_KEYWORDS    = ["upload", "document", "file", "how to upload", "attach"]
HELP_KEYWORDS      = ["help", "how", "what", "guide", "steps", "process"]
HIPAA_KEYWORDS     = ["hipaa", "privacy", "secure", "data", "confidential"]


def _check_claim_status(user_id: str, db: Session) -> str:
    if not user_id:
        return "Please log in first to check your claim status."
    claims = db.query(Claim).filter(Claim.patient_id == user_id)\
               .order_by(Claim.created_at.desc()).limit(3).all()
    if not claims:
        return f"No claims found for ID '{user_id}'. Please submit a claim via the Hospital portal first."
    lines = []
    for c in claims:
        icon = {"APPROVED": "✅", "REJECTED": "❌", "REVIEW": "🔍", "PENDING": "⏳"}.get(c.decision, "📋")
        lines.append(f"• Claim #{c.id}: {icon} {c.decision} ({c.confidence}) — {c.procedure or c.diagnosis or 'General'}")
    return "Your recent claims:\n" + "\n".join(lines) + "\n\nFor detailed explanation, go to the Patient Portal."


def _get_policies(db: Session) -> str:
    policies = db.query(Policy).filter(Policy.active == True).all()
    if not policies:
        return "No active policies found. Please contact your insurer."
    lines = [f"• {p.policy_name} (by {p.insurance_id}): Covers — {p.covered_procedures}" for p in policies]
    return "Active Insurance Policies:\n" + "\n".join(lines)


def _route_message(msg: str, user_id: str, role: str, db: Session) -> str:
    m = msg.lower().strip()

    if any(g in m for g in GREETINGS):
        role_greet = {"patient": "Patient", "hospital": "Hospital Admin", "insurer": "Insurance Reviewer"}.get(role, "User")
        return f"Hello, {role_greet}! 👋 How can I help you today? You can ask me about:\n• Claim status\n• Policy coverage\n• How to upload documents\n• HIPAA compliance"

    if any(k in m for k in STATUS_KEYWORDS):
        return _check_claim_status(user_id, db)

    if any(k in m for k in POLICY_KEYWORDS):
        return _get_policies(db)

    if any(k in m for k in UPLOAD_KEYWORDS):
        return (
            "📂 **How to Upload Documents:**\n"
            "1. Go to the Hospital Portal\n"
            "2. Enter the Patient ID (or use 'Without EHR' option)\n"
            "3. Click '+ Upload' next to each document type:\n"
            "   • Prescription\n"
            "   • Bill / Invoice\n"
            "   • Lab Report\n"
            "   • Scan Report\n"
            "   • Discharge Summary\n"
            "4. Click 'Submit Claim' — AI processes it instantly.\n\n"
            "Supported formats: PDF, JPG, PNG, TXT"
        )

    if any(k in m for k in HIPAA_KEYWORDS):
        return (
            "🔒 **HIPAA Compliance:**\n"
            "This platform follows HIPAA guidelines:\n"
            "• All data is encrypted at rest and in transit\n"
            "• Role-based access control (RBAC)\n"
            "• Audit logs for all data access\n"
            "• No PHI shared without authorization\n"
            "• Minimal necessary access principle enforced"
        )

    if any(k in m for k in HELP_KEYWORDS):
        return (
            "🏥 **ClaimAI Help Guide:**\n\n"
            "**For Patients:**\n"
            "• Enter Patient ID + Password to view claim status\n"
            "• Track your claim: Submitted → AI Review → Approved/Rejected\n\n"
            "**For Hospitals:**\n"
            "• Log in with Hospital ID (H4001 / admin)\n"
            "• Look up patient via EHR ID or enter manually\n"
            "• Upload documents and submit claim\n\n"
            "**For Insurers:**\n"
            "• Log in with Insurance ID (INS3001 / admin)\n"
            "• View AI-processed claims\n"
            "• Approve, reject, or create new policies\n\n"
            "**AI Decision Logic:**\n"
            "✅ APPROVED = Documents match + procedure covered + patient verified\n"
            "❌ REJECTED = Missing docs or excluded procedure\n"
            "🔍 REVIEW = Partial match or unclear data"
        )

    if "approved" in m and "why" in m:
        return "✅ Claims are **APPROVED** when:\n• All required documents are uploaded\n• The procedure is covered under policy\n• Patient identity is verified\n• No exclusion conditions triggered"

    if "rejected" in m and "why" in m:
        return "❌ Claims are **REJECTED** when:\n• Critical documents (prescription/discharge) are missing\n• The procedure is excluded under policy\n• Patient identity cannot be verified\n• Policy has expired"

    if "review" in m and "why" in m:
        return "🔍 Claims go to **REVIEW** when:\n• Documents are partially incomplete\n• Procedure coverage is unclear\n• Uploaded documents have low readability\n• No EHR record found (manual entry used)"

    if "contact" in m or "support" in m:
        return "📞 For support:\n• Email: support@claimai.health\n• Phone: 1800-CLAIM-AI\n• Hours: Mon–Fri, 9 AM – 6 PM\n\nFor urgent issues, contact your hospital admin."

    return (
        "I'm not sure I understood that. Here are things I can help with:\n"
        "• **Claim status** — ask 'what is my claim status?'\n"
        "• **Policy info** — ask 'what procedures are covered?'\n"
        "• **Upload help** — ask 'how do I upload documents?'\n"
        "• **HIPAA info** — ask 'is my data secure?'\n"
        "• **Approval reasons** — ask 'why was my claim rejected?'"
    )


@router.post("/message")
def chat(msg: ChatMessage, db: Session = Depends(get_db)):
    reply = _route_message(msg.message, msg.user_id, msg.role, db)
    return {"success": True, "reply": reply}
