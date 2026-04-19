"""
Auth Routes: Login only — no registration.
Returns role + token (simple session token stored in JS).
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from database.db    import get_db
from database.models import User
import hashlib, time

router = APIRouter(prefix="/auth", tags=["Auth"])


class LoginRequest(BaseModel):
    user_id:  str
    password: str


def _make_token(user_id: str) -> str:
    raw = f"{user_id}:{time.time()}:claimai_secret"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.user_id == req.user_id.strip()).first()
    if not user or user.password != req.password.strip():
        raise HTTPException(status_code=401, detail="Invalid ID or password.")
    token = _make_token(user.user_id)
    return {
        "success": True,
        "token":   token,
        "role":    user.role,
        "user_id": user.user_id,
        "name":    user.name,
    }


@router.get("/roles")
def list_sample_credentials():
    """Returns sample credentials for demo purposes."""
    return {
        "credentials": [
            {"id": "P1001",   "password": "1234",  "role": "patient"},
            {"id": "P1002",   "password": "1234",  "role": "patient"},
            {"id": "C2001",   "password": "1234",  "role": "patient (claim id)"},
            {"id": "H4001",   "password": "admin", "role": "hospital"},
            {"id": "H4002",   "password": "admin", "role": "hospital"},
            {"id": "INS3001", "password": "admin", "role": "insurer"},
            {"id": "INS3002", "password": "admin", "role": "insurer"},
        ]
    }
