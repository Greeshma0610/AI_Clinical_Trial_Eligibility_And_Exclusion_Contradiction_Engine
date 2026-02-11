"""Database models for Clinical Trial Eligibility Engine."""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class User(Base):
    """User model for authentication."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class PatientProfile(Base):
    """Structured patient profile for eligibility assessment."""

    __tablename__ = "patient_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    name = Column(String(255))
    age = Column(Integer)
    sex = Column(String(50))
    diagnosis = Column(String(500))
    # Normalized clinical data (e.g., lab values, vitals)
    clinical_data = Column(JSON, default=dict)
    raw_profile_text = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    analyses = relationship("EligibilityAnalysis", back_populates="patient")


class TrialProtocol(Base):
    """Clinical trial protocol (parsed from PDF)."""

    __tablename__ = "trial_protocols"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500))
    protocol_id = Column(String(100), index=True)
    pdf_filename = Column(String(255))
    raw_text = Column(Text)
    inclusion_criteria = Column(JSON, default=list)  # List of criterion strings
    exclusion_criteria = Column(JSON, default=list)  # List of criterion strings
    extracted_entities = Column(JSON, default=dict)  # Parsed age ranges, lab thresholds, etc.
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    analyses = relationship("EligibilityAnalysis", back_populates="trial")


class EligibilityAnalysis(Base):
    """Result of eligibility evaluation for a patient-trial pair."""

    __tablename__ = "eligibility_analyses"

    id = Column(Integer, primary_key=True, index=True)
    patient_profile_id = Column(Integer, ForeignKey("patient_profiles.id"), nullable=False)
    trial_protocol_id = Column(Integer, ForeignKey("trial_protocols.id"), nullable=False)
    is_eligible = Column(Boolean)
    inclusion_results = Column(JSON, default=list)
    exclusion_results = Column(JSON, default=list)
    silent_exclusions = Column(JSON, default=list)
    ai_explanation = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    patient = relationship("PatientProfile", back_populates="analyses")
    trial = relationship("TrialProtocol", back_populates="analyses")
