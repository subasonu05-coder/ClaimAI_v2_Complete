"""
Database connection, session management, and seed data.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base, User, Policy

DATABASE_URL = "sqlite:///./claims.db"

engine      = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# ── Pre-stored credentials (no registration) ──────────────────────────────
SEED_USERS = [
    # Patients
    {"user_id": "P1001", "password": "1234",  "role": "patient",  "name": "Alice Johnson"},
    {"user_id": "P1002", "password": "1234",  "role": "patient",  "name": "Bob Williams"},
    {"user_id": "P1003", "password": "1234",  "role": "patient",  "name": "Carol Davis"},
    # Claim IDs (also patient-role)
    {"user_id": "C2001", "password": "1234",  "role": "patient",  "name": "Claim Holder 1"},
    {"user_id": "C2002", "password": "1234",  "role": "patient",  "name": "Claim Holder 2"},
    # Hospitals
    {"user_id": "H4001", "password": "admin", "role": "hospital", "name": "City General Hospital"},
    {"user_id": "H4002", "password": "admin", "role": "hospital", "name": "Metro Health Center"},
    # Insurers
    {"user_id": "INS3001", "password": "admin", "role": "insurer", "name": "BlueCross Insurance"},
    {"user_id": "INS3002", "password": "admin", "role": "insurer", "name": "HealthShield Corp"},
]

SEED_POLICIES = [
    {
        "policy_name": "Standard Care Plan",
        "insurance_id": "INS3001",
        "covered_procedures": "mri,ct scan,x-ray,surgery,ablation,stent,bypass,ecg,ultrasound",
        "excluded_procedures": "cosmetic,liposuction,botox,experimental",
        "required_documents": "prescription,bill,lab_report",
        "max_amount": 100000.0,
        "active": True,
    },
    {
        "policy_name": "Cardiac Premium Plan",
        "insurance_id": "INS3001",
        "covered_procedures": "cardiac,angioplasty,stent,bypass,echocardiogram,ablation,mapping",
        "excluded_procedures": "cosmetic,ivf,fertility",
        "required_documents": "prescription,lab_report,discharge",
        "max_amount": 500000.0,
        "active": True,
    },
]


def init_db():
    """Create all tables and seed initial data."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Seed users
        for u in SEED_USERS:
            exists = db.query(User).filter(User.user_id == u["user_id"]).first()
            if not exists:
                db.add(User(**u))
        # Seed policies
        if db.query(Policy).count() == 0:
            for p in SEED_POLICIES:
                db.add(Policy(**p))
        db.commit()
    finally:
        db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

