"""Extract inclusion and exclusion criteria from protocol text using OpenAI."""
import json
import re
from typing import Dict, List

# Max chars to send (leave room for prompt + response)
MAX_TEXT_CHARS = 120000


def extract_criteria_with_openai(raw_text: str, api_key: str) -> Dict[str, List[str]]:
    """
    Use OpenAI to extract inclusion_criteria and exclusion_criteria from clinical trial text.
    Returns {"inclusion_criteria": [...], "exclusion_criteria": [...]}.
    """
    if not raw_text or not api_key:
        return {"inclusion_criteria": [], "exclusion_criteria": []}

    text = raw_text.strip()
    if len(text) > MAX_TEXT_CHARS:
        text = text[:MAX_TEXT_CHARS] + "\n\n[Text truncated for API limit.]"

    system_prompt = """You are an expert at parsing clinical trial protocols. Extract eligibility criteria as two lists.
Respond with ONLY a single JSON object, no other text. Use this exact structure:
{"inclusion_criteria": ["criterion 1", "criterion 2", ...], "exclusion_criteria": ["criterion 1", "criterion 2", ...]}
- inclusion_criteria: conditions that patients MUST meet to be included (e.g. age range, diagnosis, lab thresholds).
- exclusion_criteria: conditions that EXCLUDE patients (e.g. eGFR below X, pregnancy, other trials). You MUST include QTc interval (corrected QT interval) when it appears in the PDF as an exclusion: e.g. "QTc > 450 ms", "QTc (Bazett) > 480 ms", "Prolonged QTc", "QTc interval exceeding 450 ms" — extract the exact threshold and unit (ms) when given, so it can be used as an exclusion range.
Each item should be one clear, short sentence. If you cannot find any, use an empty list [] for that key."""

    user_prompt = f"Extract inclusion and exclusion criteria from this clinical trial protocol text:\n\n{text}"

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        content = (resp.choices[0].message.content or "").strip()
        # Handle markdown code block if present
        if "```" in content:
            content = re.sub(r"^```(?:json)?\s*", "", content)
            content = re.sub(r"\s*```\s*$", "", content)
        data = json.loads(content)
        inc = data.get("inclusion_criteria") or []
        exc = data.get("exclusion_criteria") or []
        if not isinstance(inc, list):
            inc = []
        if not isinstance(exc, list):
            exc = []
        inc = [str(c).strip() for c in inc if c and len(str(c).strip()) > 5]
        exc = [str(c).strip() for c in exc if c and len(str(c).strip()) > 5]
        print(f"[openai_criteria] Extracted inclusion={len(inc)}, exclusion={len(exc)}")
        return {"inclusion_criteria": inc, "exclusion_criteria": exc}
    except Exception as e:
        print(f"[openai_criteria] OpenAI extraction failed: {e}")
        return {"inclusion_criteria": [], "exclusion_criteria": []}
