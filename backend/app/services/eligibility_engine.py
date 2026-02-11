"""Eligibility evaluation engine with inclusion/exclusion matching and contradiction detection."""
import re
from typing import Dict, List, Any, Optional

from app.services.pdf_parser import extract_clinical_entities
from app.services.rag_engine import retrieve_relevant_criteria


def _normalize_value(val: Any) -> Optional[float]:
    """Convert patient value to comparable float."""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        try:
            return float(re.sub(r"[^\d.-]", "", val))
        except ValueError:
            return None
    return None


def _check_age(entities: Dict, age: Optional[int]) -> Dict:
    """Check age against trial age range."""
    if age is None:
        return {"passed": None, "message": "Patient age not provided", "criterion": "Age"}
    age_min = entities.get("age_min")
    age_max = entities.get("age_max")
    if age_min is None and age_max is None:
        return {"passed": True, "message": "No age restriction", "criterion": "Age"}

    if age_min is not None and age < age_min:
        return {
            "passed": False,
            "message": f"Patient age {age} is below minimum {age_min}",
            "criterion": f"Age {age_min}-{age_max or 'N/A'}",
        }
    if age_max is not None and age > age_max:
        return {
            "passed": False,
            "message": f"Patient age {age} exceeds maximum {age_max}",
            "criterion": f"Age {age_min or 'N/A'}-{age_max}",
        }
    return {
        "passed": True,
        "message": f"Patient age {age} within range",
        "criterion": f"Age {age_min or 'N/A'}-{age_max or 'N/A'}",
    }


def _check_egfr(entities: Dict, clinical: Dict) -> Optional[Dict]:
    """Check eGFR against trial threshold."""
    egfr = _normalize_value(clinical.get("egfr") or clinical.get("eGFR"))
    if egfr is None:
        return None

    egfr_min = entities.get("egfr_min")
    egfr_max = entities.get("egfr_max")

    if egfr_min is not None and egfr < egfr_min:
        return {
            "passed": False,
            "message": f"eGFR {egfr} is below minimum {egfr_min}",
            "criterion": f"eGFR ≥ {egfr_min}",
            "silent_exclusion": True,
        }
    if egfr_max is not None and egfr > egfr_max:
        return {
            "passed": False,
            "message": f"eGFR {egfr} exceeds maximum {egfr_max}",
            "criterion": f"eGFR ≤ {egfr_max}",
            "silent_exclusion": True,
        }
    return {
        "passed": True,
        "message": f"eGFR {egfr} within acceptable range",
        "criterion": "eGFR",
    }


def _check_creatinine(entities: Dict, clinical: Dict) -> Optional[Dict]:
    """Check creatinine against trial threshold."""
    creat = _normalize_value(clinical.get("creatinine"))
    if creat is None:
        return None
    creat_max = entities.get("creatinine_max")
    if creat_max is not None and creat > creat_max:
        return {
            "passed": False,
            "message": f"Creatinine {creat} exceeds maximum {creat_max}",
            "criterion": f"Creatinine ≤ {creat_max}",
            "silent_exclusion": True,
        }
    return {"passed": True, "message": "Creatinine within range", "criterion": "Creatinine"}


def _check_hba1c(entities: Dict, clinical: Dict) -> Optional[Dict]:
    """Check HbA1c against trial threshold."""
    hba1c = _normalize_value(clinical.get("hba1c") or clinical.get("HbA1c"))
    if hba1c is None:
        return None
    hba1c_max = entities.get("hba1c_max")
    if hba1c_max is not None and hba1c > hba1c_max:
        return {
            "passed": False,
            "message": f"HbA1c {hba1c}% exceeds maximum {hba1c_max}%",
            "criterion": f"HbA1c ≤ {hba1c_max}%",
            "silent_exclusion": True,
        }
    return {"passed": True, "message": "HbA1c within range", "criterion": "HbA1c"}


def _check_bmi(entities: Dict, clinical: Dict) -> Optional[Dict]:
    """Check BMI against trial threshold."""
    bmi = _normalize_value(clinical.get("bmi") or clinical.get("BMI"))
    if bmi is None:
        return None
    bmi_min = entities.get("bmi_min")
    bmi_max = entities.get("bmi_max")
    if bmi_min is not None and bmi < bmi_min:
        return {
            "passed": False,
            "message": f"BMI {bmi} below minimum {bmi_min}",
            "criterion": f"BMI ≥ {bmi_min}",
            "silent_exclusion": True,
        }
    if bmi_max is not None and bmi > bmi_max:
        return {
            "passed": False,
            "message": f"BMI {bmi} exceeds maximum {bmi_max}",
            "criterion": f"BMI ≤ {bmi_max}",
            "silent_exclusion": True,
        }
    return {"passed": True, "message": "BMI within range", "criterion": "BMI"}


def build_patient_query(patient: Dict) -> str:
    """Build a query string from patient profile for RAG retrieval."""
    parts = []
    if patient.get("age") is not None:
        parts.append(f"Age {patient['age']} years")
    if patient.get("diagnosis"):
        parts.append(f"Diagnosis: {patient['diagnosis']}")
    clinical = patient.get("clinical_data", {})
    for k, v in clinical.items():
        if v is not None:
            parts.append(f"{k}: {v}")
    return ". ".join(parts) if parts else "Patient profile"


def evaluate_inclusion(
    patient: Dict, trial_entities: Dict, inclusion_criteria: List[str]
) -> List[Dict]:
    """Evaluate inclusion criteria against patient profile. Uses RAG to retrieve relevant criteria."""
    results = []
    age = patient.get("age")
    clinical = patient.get("clinical_data", {})

    # Age check
    age_result = _check_age(trial_entities, age)
    results.append(age_result)

    # Numeric lab checks from extracted entities
    for check_fn in [_check_egfr, _check_creatinine, _check_hba1c, _check_bmi]:
        r = check_fn(trial_entities, clinical)
        if r is not None:
            results.append(r)

    # RAG: retrieve semantically relevant inclusion criteria using BERT embeddings + FAISS
    if inclusion_criteria:
        patient_query = build_patient_query(patient)
        relevant = retrieve_relevant_criteria(
            patient_query, inclusion_criteria, top_k=5
        )
        for crit_text, _score in relevant:
            if not any(crit_text[:50] in str(r.get("criterion", "")) for r in results):
                results.append(
                    {
                        "passed": None,
                        "message": "Requires manual review (RAG-retrieved)",
                        "criterion": crit_text[:100] + ("..." if len(crit_text) > 100 else ""),
                    }
                )
    return results


def evaluate_exclusion(
    patient: Dict, trial_entities: Dict, exclusion_criteria: List[str]
) -> List[Dict]:
    """Evaluate exclusion criteria and identify silent exclusion triggers. Uses RAG for semantic retrieval."""
    results = []
    clinical = patient.get("clinical_data", {})

    for check_fn in [_check_egfr, _check_creatinine, _check_hba1c, _check_bmi]:
        r = check_fn(trial_entities, clinical)
        if r is not None and not r.get("passed", True):
            r["silent_exclusion"] = r.get("silent_exclusion", True)
            results.append(r)

    # RAG: retrieve semantically relevant exclusion criteria
    if exclusion_criteria:
        patient_query = build_patient_query(patient)
        relevant = retrieve_relevant_criteria(
            patient_query, exclusion_criteria, top_k=10
        )
        for crit_text, _score in relevant:
            if not any(
                crit_text[:50] in str(r.get("criterion", "")) for r in results
            ):
                results.append(
                    {
                        "passed": None,
                        "message": "Manual verification needed (RAG-retrieved)",
                        "criterion": crit_text[:120] + ("..." if len(crit_text) > 120 else ""),
                        "silent_exclusion": False,
                    }
                )
    return results


def generate_explanation(
    inclusion_results: List[Dict],
    exclusion_results: List[Dict],
    silent_exclusions: List[Dict],
    memory_context: Optional[List[Dict]] = None,
) -> str:
    """Generate human-readable AI explanation of eligibility."""
    lines = []
    passed_inc = [r for r in inclusion_results if r.get("passed") is True]
    failed_inc = [r for r in inclusion_results if r.get("passed") is False]
    failed_exc = [r for r in exclusion_results if r.get("passed") is False]
    silent = [r for r in silent_exclusions if r.get("silent_exclusion")]

    if failed_inc:
        lines.append("**Inclusion criteria not met:**")
        for r in failed_inc:
            lines.append(f"- {r.get('message', r.get('criterion', 'N/A'))}")
        lines.append("")

    if failed_exc or silent:
        lines.append("**Exclusion triggers (patient does not meet eligibility):**")
        for r in failed_exc + silent:
            msg = r.get("message", r.get("criterion", "N/A"))
            if r.get("silent_exclusion"):
                lines.append(f"- ⚠️ **Silent exclusion:** {msg}")
            else:
                lines.append(f"- {msg}")
        lines.append("")

    if passed_inc:
        lines.append("**Criteria satisfied:**")
        for r in passed_inc[:5]:
            lines.append(f"- {r.get('message', r.get('criterion', 'N/A'))}")

    if memory_context:
        lines.append("")
        lines.append("**Similar past cases (Mem0 memory):**")
        for ctx in memory_context[:3]:
            content = ctx.get("memory", ctx.get("content", ctx)) if isinstance(ctx, dict) else str(ctx)
            if isinstance(content, dict):
                content = content.get("content", str(content))
            lines.append(f"- {str(content)[:200]}...")

    if not lines:
        lines.append(
            "Eligibility could not be fully automated. Please review the inclusion and exclusion "
            "criteria manually against the patient profile."
        )

    return "\n".join(lines)


def run_eligibility_analysis(
    patient_profile: Dict,
    trial_protocol: Dict,
    memory_context: Optional[List[Dict]] = None,
) -> Dict:
    """
    Run full eligibility analysis: inclusion, exclusion, silent exclusions, and explanation.
    Uses BERT (Sentence Transformers) + FAISS for RAG-based criteria retrieval.
    """
    entities = trial_protocol.get("extracted_entities", {})
    inclusion_criteria = trial_protocol.get("inclusion_criteria", [])
    exclusion_criteria = trial_protocol.get("exclusion_criteria", [])

    inclusion_results = evaluate_inclusion(patient_profile, entities, inclusion_criteria)
    exclusion_results = evaluate_exclusion(patient_profile, entities, exclusion_criteria)

    silent_exclusions = [
        r for r in exclusion_results if r.get("silent_exclusion") and not r.get("passed")
    ]

    any_inclusion_fail = any(r.get("passed") is False for r in inclusion_results)
    any_exclusion_fail = any(r.get("passed") is False for r in exclusion_results)
    is_eligible = not (any_inclusion_fail or any_exclusion_fail)

    ai_explanation = generate_explanation(
        inclusion_results, exclusion_results, silent_exclusions, memory_context
    )

    return {
        "is_eligible": is_eligible,
        "inclusion_results": inclusion_results,
        "exclusion_results": exclusion_results,
        "silent_exclusions": silent_exclusions,
        "ai_explanation": ai_explanation,
    }
