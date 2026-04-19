"""
SQLAlchemy ORM models for the claims database.
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class User(Base):
    """Pre-stored credentials — no registration allowed."""
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    user_id    = Column(String, unique=True, index=True)   # P1001 / H4001 / INS3001
    password   = Column(String)
    role       = Column(String)                            # patient / hospital / insurer
    name       = Column(String, default="")
    created_at = Column(DateTime, default=datetime.utcnow)


class Patient(Base):
    """Patient master record — upserted (no duplicates)."""
    __tablename__ = "patients"

    id             = Column(Integer, primary_key=True, autoincrement=True)
    patient_id     = Column(String, unique=True, index=True)  # P1001 or EHR id
    name           = Column(String, default="")
    age            = Column(String, default="")
    gender         = Column(String, default="")
    diagnosis      = Column(String, default="")
    phone          = Column(String, default="")
    address        = Column(Text,   default="")
    ehr_id         = Column(String, default="")   # optional EHR link
    created_at     = Column(DateTime, default=datetime.utcnow)
    updated_at     = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Policy(Base):
    """Insurance policies created by insurer."""
    __tablename__ = "policies"

    id                  = Column(Integer, primary_key=True, autoincrement=True)
    policy_name         = Column(String)
    insurance_id        = Column(String)                   # INS3001
    covered_procedures  = Column(Text)                     # comma-separated
    excluded_procedures = Column(Text, default="")
    required_documents  = Column(Text)                     # comma-separated
    max_amount          = Column(Float, default=0.0)
    active              = Column(Boolean, default=True)
    created_at          = Column(DateTime, default=datetime.utcnow)


class Claim(Base):
    __tablename__ = "claims"

    id              = Column(Integer, primary_key=True, index=True, autoincrement=True)
    patient_id      = Column(String, index=True)
    patient_name    = Column(String)
    diagnosis       = Column(String)
    procedure       = Column(String)
    amount          = Column(Float, default=0.0)
    documents       = Column(Text)
    decision        = Column(String, default="PENDING")   # APPROVED / REJECTED / REVIEW / PENDING
    confidence      = Column(String, default="0%")
    reason          = Column(Text)
    xai_explanation = Column(Text)                        # structured XAI breakdown
    extracted_data  = Column(Text)
    policy_clauses  = Column(Text)
    policy_id       = Column(Integer, default=None)       # matched policy
    status          = Column(String, default="Submitted")
    reviewer_action = Column(String)
    hospital_id     = Column(String, default="")
    insurance_id    = Column(String, default="")
    has_ehr         = Column(Boolean, default=False)
    created_at      = Column(DateTime, default=datetime.utcnow)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
