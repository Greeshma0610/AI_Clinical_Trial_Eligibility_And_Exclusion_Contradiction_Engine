"""Eligibility analysis API routes."""
import hashlib
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db, init_db
from app.models import PatientProfile, TrialProtocol, EligibilityAnalysis
from app.schemas import (
    PatientProfileCreate,
    PatientProfileResponse,
    EligibilityAnalysisResponse,
    EligibilityResult,
    TrialProtocolResponse,
)
from app.services.pdf_parser import parse_trial_protocol
from app.services.eligibility_engine import run_eligibility_analysis, build_patient_query
from app.services.redis_cache import cache_analysis, get_cached_analysis, cache_protocol, get_cached_protocol
from app.services.memory import add_memory, search_memory

router = APIRouter(prefix="/api", tags=["eligibility"])

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


def _dict_to_result(d: dict) -> EligibilityResult:
    return EligibilityResult(
        passed=d.get("passed"),
        message=d.get("message", ""),
        criterion=d.get("criterion"),
        silent_exclusion=d.get("silent_exclusion"),
    )


@router.post("/patient-profiles", response_model=PatientProfileResponse)
def create_patient_profile(
    profile: PatientProfileCreate, db: Session = Depends(get_db)
):
    """Create a structured patient profile."""
    init_db()
    pp = PatientProfile(
        name=profile.name,
        age=profile.age,
        sex=profile.sex,
        diagnosis=profile.diagnosis,
        clinical_data=profile.clinical_data or {},
        raw_profile_text=profile.raw_profile_text,
    )
    db.add(pp)
    db.commit()
    db.refresh(pp)
    return pp


@router.post("/trial-protocols/upload", response_model=TrialProtocolResponse)
def upload_trial_protocol(
    file: UploadFile = File(...),
    title: str = Form(None),
    protocol_id: str = Form(None),
    db: Session = Depends(get_db),
):
    """Upload and parse a clinical trial protocol PDF."""
    init_db()
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "PDF file required")

    ext = Path(file.filename).suffix or ".pdf"
    save_path = UPLOAD_DIR / f"{uuid.uuid4()}{ext}"
    try:
        content = file.file.read()
        save_path.write_bytes(content)
    finally:
        file.file.seek(0)

    cache_key = hashlib.sha256(content).hexdigest()[:16]
    cached = get_cached_protocol(cache_key)
    if cached:
        parsed = cached
    else:
        parsed = parse_trial_protocol(save_path)
        cache_protocol(cache_key, parsed)

    trial = TrialProtocol(
        title=title or file.filename,
        protocol_id=protocol_id,
        pdf_filename=file.filename,
        raw_text=parsed.get("raw_text", ""),
        inclusion_criteria=parsed.get("inclusion_criteria", []),
        exclusion_criteria=parsed.get("exclusion_criteria", []),
        extracted_entities=parsed.get("extracted_entities", {}),
    )
    db.add(trial)
    db.commit()
    db.refresh(trial)
    return trial


class AnalyzeRequest(BaseModel):
    """Request body for eligibility analysis."""

    patient_profile_id: int
    trial_protocol_id: int


@router.post("/analyze", response_model=EligibilityAnalysisResponse)
def analyze_eligibility(
    req: AnalyzeRequest,
    db: Session = Depends(get_db),
):
    """Run eligibility analysis for a patient-trial pair."""
    init_db()
    patient_profile_id = req.patient_profile_id
    trial_protocol_id = req.trial_protocol_id
    patient = db.query(PatientProfile).filter(PatientProfile.id == patient_profile_id).first()
    trial = db.query(TrialProtocol).filter(TrialProtocol.id == trial_protocol_id).first()

    if not patient:
        raise HTTPException(404, "Patient profile not found")
    if not trial:
        raise HTTPException(404, "Trial protocol not found")

    cache_key = f"{patient_profile_id}_{trial_protocol_id}"
    cached = get_cached_analysis(cache_key)
    if cached:
        return EligibilityAnalysisResponse(
            is_eligible=cached["is_eligible"],
            inclusion_results=[_dict_to_result(r) for r in cached["inclusion_results"]],
            exclusion_results=[_dict_to_result(r) for r in cached["exclusion_results"]],
            silent_exclusions=[_dict_to_result(r) for r in cached["silent_exclusions"]],
            ai_explanation=cached["ai_explanation"],
        )

    patient_dict = {
        "age": patient.age,
        "sex": patient.sex,
        "diagnosis": patient.diagnosis,
        "clinical_data": patient.clinical_data or {},
    }
    trial_dict = {
        "inclusion_criteria": trial.inclusion_criteria or [],
        "exclusion_criteria": trial.exclusion_criteria or [],
        "extracted_entities": trial.extracted_entities or {},
    }

    # Mem0: search for similar past cases to enrich explanation
    patient_query = build_patient_query(patient_dict)
    memory_context = search_memory(patient_query, limit=3)

    result = run_eligibility_analysis(
        patient_dict, trial_dict, memory_context=memory_context
    )

    # Mem0: store this analysis for future retrieval
    add_memory(
        str(patient_profile_id), str(trial_protocol_id), result
    )

    analysis = EligibilityAnalysis(
        patient_profile_id=patient_profile_id,
        trial_protocol_id=trial_protocol_id,
        is_eligible=result["is_eligible"],
        inclusion_results=result["inclusion_results"],
        exclusion_results=result["exclusion_results"],
        silent_exclusions=result["silent_exclusions"],
        ai_explanation=result["ai_explanation"],
    )
    db.add(analysis)
    db.commit()

    cache_analysis(cache_key, result)

    return EligibilityAnalysisResponse(
        is_eligible=result["is_eligible"],
        inclusion_results=[_dict_to_result(r) for r in result["inclusion_results"]],
        exclusion_results=[_dict_to_result(r) for r in result["exclusion_results"]],
        silent_exclusions=[_dict_to_result(r) for r in result["silent_exclusions"]],
        ai_explanation=result["ai_explanation"],
    )


@router.get("/patient-profiles/{profile_id}", response_model=PatientProfileResponse)
def get_patient_profile(profile_id: int, db: Session = Depends(get_db)):
    """Get patient profile by ID."""
    pp = db.query(PatientProfile).filter(PatientProfile.id == profile_id).first()
    if not pp:
        raise HTTPException(404, "Patient profile not found")
    return pp


@router.get("/trial-protocols/{trial_id}", response_model=TrialProtocolResponse)
def get_trial_protocol(trial_id: int, db: Session = Depends(get_db)):
    """Get trial protocol by ID."""
    t = db.query(TrialProtocol).filter(TrialProtocol.id == trial_id).first()
    if not t:
        raise HTTPException(404, "Trial protocol not found")
    return t


@router.get("/patient-profiles")
def list_patient_profiles(db: Session = Depends(get_db)):
    """List all patient profiles."""
    init_db()
    return db.query(PatientProfile).order_by(PatientProfile.created_at.desc()).all()


@router.post("/trial-protocols/sample", response_model=TrialProtocolResponse)
def create_sample_trial(db: Session = Depends(get_db)):
    """Create a sample trial with predefined inclusion/exclusion criteria (ondansetron/ECG study)."""
    init_db()
    trial = TrialProtocol(
        title="Ondansetron & ECG Study (Sample)",
        protocol_id="SAMPLE-001",
        pdf_filename=None,
        raw_text="",
        inclusion_criteria=[
            "Adult patients 18 and older",
            "Presented to the ED",
            "Had an ECG prior to ondansetron administration",
        ],
        exclusion_criteria=[
            "Administration of other known QT-prolonging medications",
            "Ondansetron administered prior to ECG",
        ],
        extracted_entities={"age_min": 18, "age_max": 70, "egfr_min": 30},
    )
    db.add(trial)
    db.commit()
    db.refresh(trial)
    return trial


@router.get("/trial-protocols")
def list_trial_protocols(db: Session = Depends(get_db)):
    """List all trial protocols."""
    init_db()
    return db.query(TrialProtocol).order_by(TrialProtocol.created_at.desc()).all()
