"""Trial protocol PDF ingestion and parsing."""
import re
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Union

import pdfplumber
from PyPDF2 import PdfReader


def extract_text_from_pdf(pdf_path: Union[str, Path]) -> str:
    """Extract raw text from PDF using pdfplumber (better for tables) and PyPDF fallback."""
    text_parts = []
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
    except Exception:
        try:
            reader = PdfReader(pdf_path)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        except Exception:
            return ""
    return "\n\n".join(text_parts)


def _find_section(text: str, section_keywords: List[str]) -> Optional[str]:
    """Find content after a section heading."""
    pattern = r"(?:" + "|".join(re.escape(k) for k in section_keywords) + r")\s*[:.]?\s*([^\n]+(?:\n(?![A-Z][a-z]+:)[^\n]+)*)"
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else None


def extract_inclusion_criteria(text: str) -> List[str]:
    """Extract inclusion criteria from protocol text."""
    keywords = [
        r"inclusion\s+criteria",
        r"inclusion\s+criteria\s*:",
        r"eligible\s+if",
        r"patients?\s+will\s+be\s+included",
    ]
    section = _find_section(text, keywords)
    if not section:
        return []
    criteria = re.split(r"\n\s*[\d.)\-]\s+|\n\s*•\s*|\n\s*-\s+|\n\s*\*\s+", section)
    return [c.strip() for c in criteria if len(c.strip()) > 10]


def extract_exclusion_criteria(text: str) -> List[str]:
    """Extract exclusion criteria from protocol text."""
    keywords = [
        r"exclusion\s+criteria",
        r"exclusion\s+criteria\s*:",
        r"patients?\s+will\s+be\s+excluded",
        r"not\s+eligible\s+if",
    ]
    section = _find_section(text, keywords)
    if not section:
        return []
    criteria = re.split(r"\n\s*[\d.)\-]\s+|\n\s*•\s*|\n\s*-\s+|\n\s*\*\s+", section)
    return [c.strip() for c in criteria if len(c.strip()) > 10]


def extract_clinical_entities(text: str) -> Dict:
    """Extract structured clinical entities (age ranges, lab thresholds) from text."""
    entities = {}

    # Age range patterns
    age_patterns = [
        r"ages?\s*(?:of\s*)?(\d+)\s*(?:to|-|–)\s*(\d+)",
        r"(\d+)\s*(?:to|-|–)\s*(\d+)\s*years?\s*old",
        r"between\s*(\d+)\s*and\s*(\d+)\s*years?",
        r"≥?\s*(\d+)\s*(?:years?\s*)?(?:and|to|–)\s*<=\s*(\d+)",
        r"(\d+)\s*-\s*(\d+)\s*years?",
    ]
    for p in age_patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            entities["age_min"] = int(m.group(1))
            entities["age_max"] = int(m.group(2))
            break

    # eGFR
    egfr_match = re.search(r"eGFR\s*(?:<|below|under)\s*(\d+)", text, re.IGNORECASE)
    if egfr_match:
        entities["egfr_min"] = int(egfr_match.group(1))

    egfr_match = re.search(r"eGFR\s*(?:>|above|over)\s*(\d+)", text, re.IGNORECASE)
    if egfr_match:
        entities["egfr_max"] = int(egfr_match.group(1))

    # Creatinine
    creat_match = re.search(
        r"creatinine\s*(?:>|above|>\s*)?(\d+\.?\d*)\s*(?:mg/dL|mmol/L)?",
        text,
        re.IGNORECASE,
    )
    if creat_match:
        entities["creatinine_max"] = float(creat_match.group(1))

    # HbA1c
    hba1c_match = re.search(r"HbA1c\s*(?:>|≥|above)\s*(\d+\.?\d*)%?", text, re.IGNORECASE)
    if hba1c_match:
        entities["hba1c_max"] = float(hba1c_match.group(1))

    # BMI
    bmi_match = re.search(r"BMI\s*(?:>|≥|above)\s*(\d+\.?\d*)", text, re.IGNORECASE)
    if bmi_match:
        entities["bmi_max"] = float(bmi_match.group(1))

    bmi_match = re.search(r"BMI\s*(?:<|below)\s*(\d+\.?\d*)", text, re.IGNORECASE)
    if bmi_match:
        entities["bmi_min"] = float(bmi_match.group(1))

    return entities


def parse_trial_protocol(pdf_path: Union[str, Path]) -> Dict:
    """Full pipeline: extract text and parse criteria + entities."""
    raw_text = extract_text_from_pdf(pdf_path)
    inclusion = extract_inclusion_criteria(raw_text)
    exclusion = extract_exclusion_criteria(raw_text)
    entities = extract_clinical_entities(raw_text)

    # Also search in combined criteria text for entities
    combined = " ".join(inclusion + exclusion)
    if combined:
        extra = extract_clinical_entities(combined)
        for k, v in extra.items():
            if k not in entities:
                entities[k] = v

    return {
        "raw_text": raw_text,
        "inclusion_criteria": inclusion,
        "exclusion_criteria": exclusion,
        "extracted_entities": entities,
    }
