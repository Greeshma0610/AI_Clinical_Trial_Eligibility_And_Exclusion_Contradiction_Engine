"""Memory layer using Mem0 for storing/retrieving eligibility context."""
from typing import Optional, List, Dict

_mem0_memory = None


def _get_mem0():
    """Lazy load Mem0 Memory client."""
    global _mem0_memory
    if _mem0_memory is None:
        try:
            from mem0 import Memory

            _mem0_memory = Memory()
        except Exception:
            _mem0_memory = None
    return _mem0_memory


def add_memory(
    patient_id: str, trial_id: str, analysis: Dict, user_id: Optional[str] = None
) -> bool:
    """Store eligibility analysis in memory for context retrieval."""
    memory = _get_mem0()
    if not memory:
        return False
    try:
        content = (
            f"Patient {patient_id} vs Trial {trial_id}: "
            f"Eligible={analysis.get('is_eligible')}. "
            f"Silent exclusions: {analysis.get('silent_exclusions', [])}. "
            f"Explanation: {analysis.get('ai_explanation', '')[:500]}"
        )
        memory.add(
            messages=[{"role": "user", "content": content}],
            user_id=user_id or "default",
        )
        return True
    except Exception:
        return False


def search_memory(
    query: str, user_id: Optional[str] = None, limit: int = 5
) -> List[Dict]:
    """Search past eligibility analyses for similar cases."""
    memory = _get_mem0()
    if not memory:
        return []
    try:
        resp = memory.search(
            query=query, filters={"user_id": user_id or "default"}, limit=limit
        )
        if isinstance(resp, dict) and "results" in resp:
            return resp["results"]
        return resp if isinstance(resp, list) else []
    except Exception:
        return []
