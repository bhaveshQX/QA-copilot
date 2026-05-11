"""Base agent class for all AI agents."""

import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Optional
from app.utils.groq_client import chat_completion
from app.config import settings

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all AI agents.
    
    Each agent:
    - Uses a separate prompt
    - Returns strict JSON
    - Is stateless
    - Has retry logic via the orchestrator
    """

    def __init__(self):
        self.name: str = self.__class__.__name__
        self.model: str = settings.GROQ_MODEL_HEAVY
        self.temperature: float = 0.0
        self.max_tokens: int = 4096
        self.max_retries: int = 3

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        ...

    @abstractmethod
    def build_user_prompt(self, context: dict) -> str:
        """Build the user prompt from context."""
        ...

    @abstractmethod
    def validate_output(self, output: dict) -> dict:
        """Validate the agent's output against expected schema."""
        ...

    async def execute(self, context: dict) -> dict:
        """
        Execute the agent's task.
        
        Args:
            context: Input data for the agent
            
        Returns:
            dict with keys: result, model, prompt_tokens, completion_tokens, latency_ms
        """
        user_prompt = self.build_user_prompt(context)

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        logger.info(f"[{self.name}] Executing with model={self.model}")

        response = await chat_completion(
            messages=messages,
            model=self.model,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )

        content = response["content"]

        # Check for parse errors
        if isinstance(content, dict) and content.get("_parse_error"):
            raise ValueError(f"[{self.name}] Failed to parse JSON response")

        # Validate output
        validated = self.validate_output(content)

        logger.info(
            f"[{self.name}] Completed in {response['latency_ms']}ms "
            f"(tokens: {response['prompt_tokens']}+{response['completion_tokens']})"
        )

        return {
            "result": validated,
            "agent": self.name,
            "model": response["model"],
            "prompt_tokens": response["prompt_tokens"],
            "completion_tokens": response["completion_tokens"],
            "latency_ms": response["latency_ms"],
        }
