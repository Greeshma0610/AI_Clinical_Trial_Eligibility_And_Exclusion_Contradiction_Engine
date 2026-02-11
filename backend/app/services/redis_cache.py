"""Redis caching for eligibility results and protocol parsing."""
import json
from typing import Optional, Any

_redis_client = None


def _get_redis():
    """Get Redis client (lazy init)."""
    global _redis_client
    if _redis_client is None:
        try:
            from app.config import get_settings

            import redis

            settings = get_settings()
            _redis_client = redis.from_url(settings.REDIS_URL)
        except Exception:
            _redis_client = None
    return _redis_client


def cache_analysis(key: str, data: dict, ttl: int = 3600) -> bool:
    """Cache eligibility analysis result."""
    r = _get_redis()
    if not r:
        return False
    try:
        r.setex(f"analysis:{key}", ttl, json.dumps(data))
        return True
    except Exception:
        return False


def get_cached_analysis(key: str) -> Optional[dict]:
    """Retrieve cached analysis."""
    r = _get_redis()
    if not r:
        return None
    try:
        raw = r.get(f"analysis:{key}")
        return json.loads(raw) if raw else None
    except Exception:
        return None


def cache_protocol(key: str, data: dict, ttl: int = 86400) -> bool:
    """Cache parsed protocol."""
    r = _get_redis()
    if not r:
        return False
    try:
        r.setex(f"protocol:{key}", ttl, json.dumps(data))
        return True
    except Exception:
        return False


def get_cached_protocol(key: str) -> Optional[dict]:
    """Retrieve cached protocol."""
    r = _get_redis()
    if not r:
        return None
    try:
        raw = r.get(f"protocol:{key}")
        return json.loads(raw) if raw else None
    except Exception:
        return None
