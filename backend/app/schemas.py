"""Pydantic schemas for API request/response."""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: str
    password: str
    full_name: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


class PatientProfileCreate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    sex: Optional[str] = None
    diagnosis: Optional[str] = None
    clinical_data: Optional[Dict[str, Any]] = None
    raw_profile_text: Optional[str] = None


class PatientProfileResponse(BaseModel):
    id: int
    name: Optional[str] = None
    age: Optional[int] = None
    sex: Optional[str] = None
    diagnosis: Optional[str] = None
    clinical_data: Optional[Dict] = None
    raw_profile_text: Optional[str] = None

    class Config:
        from_attributes = True


class EligibilityResult(BaseModel):
    passed: Optional[bool]
    message: str
    criterion: Optional[str] = None
    silent_exclusion: Optional[bool] = None


class EligibilityAnalysisResponse(BaseModel):
    is_eligible: bool
    inclusion_results: List[EligibilityResult]
    exclusion_results: List[EligibilityResult]
    silent_exclusions: List[EligibilityResult]
    ai_explanation: str


class TrialProtocolResponse(BaseModel):
    id: int
    title: Optional[str] = None
    protocol_id: Optional[str] = None
    inclusion_criteria: List[str] = []
    exclusion_criteria: List[str] = []
    extracted_entities: Dict = {}

    class Config:
        from_attributes = True
