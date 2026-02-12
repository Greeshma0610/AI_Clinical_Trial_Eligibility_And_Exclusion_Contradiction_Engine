"""Extract age range from PDF text using BERT question-answering."""
import re
from typing import Dict, List, Optional

# Lazy-loaded QA pipeline (BERT-based)
_qa_pipeline = None

# Max context length for BERT (tokens); ~4 chars per token -> ~2000 chars per chunk safe
MAX_CONTEXT_CHARS = 3500


def _get_qa_pipeline():
    """Lazy load Hugging Face question-answering pipeline (BERT-based)."""
    global _qa_pipeline
    if _qa_pipeline is None:
        try:
            from transformers import pipeline
            # Small, fast model; good for extractive QA on short answers like numbers
            _qa_pipeline = pipeline(
                "question-answering",
                model="distilbert-base-cased-distilled-squad",
                tokenizer="distilbert-base-cased-distilled-squad",
            )
            print("[bert_age] Loaded QA model: distilbert-base-cased-distilled-squad")
        except Exception as e:
            print(f"[bert_age] Failed to load QA model: {e}")
    return _qa_pipeline


def _chunk_text(text: str, max_chars: int = MAX_CONTEXT_CHARS) -> List[str]:
    """Split text into chunks that fit BERT context, trying to break at sentence boundaries."""
    if len(text) <= max_chars:
        return [text] if text.strip() else []
    chunks = []
    rest = text
    while rest:
        chunk = rest[:max_chars]
        last_period = chunk.rfind(". ")
        last_newline = chunk.rfind("\n")
        split_at = max(last_period, last_newline)
        if split_at > max_chars // 2:
            chunk, rest = rest[: split_at + 1], rest[split_at + 1 :].lstrip()
        else:
            chunk, rest = rest[:max_chars], rest[max_chars:].lstrip()
        if chunk.strip():
            chunks.append(chunk)
    return chunks


def _parse_age_from_answer(answer: str) -> Optional[int]:
    """Extract a single integer age from QA model answer string."""
    if not answer or not answer.strip():
        return None
    # Remove commas, "years", "y.o.", etc.
    cleaned = re.sub(r"\s*years?\s*old?\s*", "", answer.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*y\.?o\.?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.replace(",", "").strip()
    # First number in string (integer)
    match = re.search(r"\d+", cleaned)
    if match:
        val = int(match.group())
        if 0 <= val <= 120:
            return val
    return None


def extract_ages_with_bert(text: str) -> Dict[str, int]:
    """
    Use BERT QA to find minimum and maximum age mentioned in text.
    Returns dict with optional 'age_min' and 'age_max' (integers).
    """
    pipeline = _get_qa_pipeline()
    if pipeline is None:
        return {}

    result = {}
    questions = [
        ("What is the minimum age in years?", "age_min"),
        ("What is the maximum age in years?", "age_max"),
        ("What is the lower age limit in years?", "age_min"),
        ("What is the upper age limit in years?", "age_max"),
    ]

    chunks = _chunk_text(text)
    if not chunks:
        print("[bert_age] No text chunks to run QA on")
        return {}

    print(f"[bert_age] Running QA on {len(chunks)} chunk(s), total {len(text)} chars")

    for question, key in questions:
        if key in result:
            continue
        for i, context in enumerate(chunks):
            try:
                out = pipeline(question=question, context=context, max_answer_len=20)
                answer = (out or {}).get("answer", "").strip()
                if not answer:
                    continue
                age = _parse_age_from_answer(answer)
                if age is not None:
                    if key not in result:
                        result[key] = age
                        print(f"[bert_age] QA '{question[:40]}...' -> answer={answer!r} -> {key}={age}")
                    else:
                        if key == "age_min":
                            result[key] = min(result[key], age)
                        else:
                            result[key] = max(result[key], age)
                    break
            except Exception as e:
                print(f"[bert_age] QA error on chunk {i}: {e}")
                continue

    # Ensure age_min <= age_max (fix QA sometimes returning inverted or unrelated numbers)
    if "age_min" in result and "age_max" in result and result["age_min"] > result["age_max"]:
        result["age_min"], result["age_max"] = result["age_max"], result["age_min"]
        print(f"[bert_age] Normalized inverted range -> age_min={result['age_min']}, age_max={result['age_max']}")

    if result:
        print(f"[bert_age] BERT extracted ages: {result}")
    else:
        print("[bert_age] BERT did not extract any ages")
    return result
