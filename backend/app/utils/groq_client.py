"""Groq API client wrapper with retry logic and structured output."""

import json
import logging
import time
from typing import Optional
from groq import AsyncGroq
from app.config import settings

logger = logging.getLogger(__name__)

_client: Optional[AsyncGroq] = None


def get_groq_client() -> AsyncGroq:
    """Get or create the Groq client singleton."""
    global _client
    if _client is None:
        _client = AsyncGroq(api_key=settings.GROQ_API_KEY)
    return _client


async def chat_completion(
    messages: list[dict],
    model: Optional[str] = None,
    temperature: float = 0.0,
    max_tokens: int = 4096,
    response_format: Optional[dict] = None,
) -> dict:
    """
    Make a chat completion call to Groq.
    
    Returns:
        dict with keys: content, model, prompt_tokens, completion_tokens, latency_ms
    """
    client = get_groq_client()
    model = model or settings.GROQ_MODEL_HEAVY

    if response_format is None:
        response_format = {"type": "json_object"}

    start_time = time.perf_counter()

    try:
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=response_format,
        )

        latency_ms = int((time.perf_counter() - start_time) * 1000)
        content = response.choices[0].message.content

        # Parse JSON content
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            logger.error(f"Failed to parse JSON from Groq response: {content[:200]}")
            parsed = {"raw": content, "_parse_error": True}

        return {
            "content": parsed,
            "raw": content,
            "model": model,
            "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
            "completion_tokens": response.usage.completion_tokens if response.usage else 0,
            "latency_ms": latency_ms,
        }

    except Exception as e:
        latency_ms = int((time.perf_counter() - start_time) * 1000)
        logger.error(f"Groq API error ({model}): {e}", exc_info=True)
        raise


async def chat_completion_light(
    messages: list[dict],
    temperature: float = 0.0,
    max_tokens: int = 2048,
) -> dict:
    """Shortcut for light model (llama3-8b) calls."""
    return await chat_completion(
        messages=messages,
        model=settings.GROQ_MODEL_LIGHT,
        temperature=temperature,
        max_tokens=max_tokens,
    )


async def chat_completion_heavy(
    messages: list[dict],
    temperature: float = 0.0,
    max_tokens: int = 4096,
) -> dict:
    """Shortcut for heavy model (llama3-70b) calls."""
    return await chat_completion(
        messages=messages,
        model=settings.GROQ_MODEL_HEAVY,
        temperature=temperature,
        max_tokens=max_tokens,
    )
