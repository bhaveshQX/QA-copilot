"""Retry handler for AI agent calls."""

import logging
import asyncio
from typing import Callable, Any, Optional

logger = logging.getLogger(__name__)


class RetryConfig:
    """Configuration for retry behavior."""

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 10.0,
        exponential_backoff: bool = True,
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_backoff = exponential_backoff


DEFAULT_CONFIG = RetryConfig()


async def retry_with_backoff(
    func: Callable,
    *args,
    config: Optional[RetryConfig] = None,
    on_retry: Optional[Callable] = None,
    **kwargs,
) -> Any:
    """
    Execute a function with retry logic and exponential backoff.
    
    Args:
        func: Async function to execute
        config: Retry configuration
        on_retry: Optional callback called on each retry with (attempt, error)
    """
    config = config or DEFAULT_CONFIG
    last_error = None

    for attempt in range(1, config.max_retries + 1):
        try:
            result = await func(*args, **kwargs)
            if attempt > 1:
                logger.info(f"Succeeded on attempt {attempt}")
            return result
        except Exception as e:
            last_error = e
            logger.warning(
                f"Attempt {attempt}/{config.max_retries} failed: {type(e).__name__}: {e}"
            )

            if attempt < config.max_retries:
                if config.exponential_backoff:
                    delay = min(config.base_delay * (2 ** (attempt - 1)), config.max_delay)
                else:
                    delay = config.base_delay

                logger.info(f"Retrying in {delay:.1f}s...")

                if on_retry:
                    try:
                        await on_retry(attempt, e) if asyncio.iscoroutinefunction(on_retry) else on_retry(attempt, e)
                    except Exception:
                        pass

                await asyncio.sleep(delay)

    logger.error(f"All {config.max_retries} attempts failed")
    raise last_error


async def retry_agent_execution(agent, context: dict, max_retries: int = 3) -> dict:
    """
    Retry an agent execution with logging.
    
    Returns the agent's result dict on success.
    Raises the last exception on failure.
    """
    async def _execute():
        return await agent.execute(context)

    def _on_retry(attempt, error):
        logger.warning(f"[{agent.name}] Retry {attempt}: {error}")

    config = RetryConfig(max_retries=max_retries, base_delay=1.0)
    return await retry_with_backoff(_execute, config=config, on_retry=_on_retry)
