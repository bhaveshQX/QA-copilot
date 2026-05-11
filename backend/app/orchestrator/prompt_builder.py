"""Prompt builder utility."""

import hashlib
import logging
from typing import Optional
from app.utils.cache import cache_get, cache_set

logger = logging.getLogger(__name__)


def build_prompt(template: str, **kwargs) -> str:
    """Build a prompt from a template with variable substitution."""
    try:
        return template.format(**kwargs)
    except KeyError as e:
        logger.error(f"Missing prompt variable: {e}")
        raise ValueError(f"Missing prompt variable: {e}")


def truncate_text(text: str, max_chars: int = 3000) -> str:
    """Truncate text to stay within token limits."""
    if len(text) <= max_chars:
        return text
    truncated = text[:max_chars]
    return truncated + f"\n\n[... truncated, {len(text) - max_chars} chars omitted ...]"


def compute_prompt_hash(system_prompt: str, user_prompt: str) -> str:
    """Compute a hash for cache key generation."""
    combined = f"{system_prompt}::{user_prompt}"
    return hashlib.sha256(combined.encode()).hexdigest()[:16]


async def get_cached_result(system_prompt: str, user_prompt: str) -> Optional[dict]:
    """Check cache for a previous result with the same prompts."""
    cache_key = f"ai:result:{compute_prompt_hash(system_prompt, user_prompt)}"
    return await cache_get(cache_key)


async def cache_result(system_prompt: str, user_prompt: str, result: dict, ttl: int = 3600):
    """Cache an AI result."""
    cache_key = f"ai:result:{compute_prompt_hash(system_prompt, user_prompt)}"
    await cache_set(cache_key, result, ttl=ttl)
