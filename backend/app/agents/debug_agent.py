"""Debug Agent - Analyzes logs and suggests root cause + fixes."""

import json
import logging
from app.agents.base_agent import BaseAgent
from app.prompts.debug import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from app.config import settings

logger = logging.getLogger(__name__)


class DebugAgent(BaseAgent):
    """Analyzes error context to find root causes and suggest fixes."""

    def __init__(self):
        super().__init__()
        self.model = settings.GROQ_MODEL_HEAVY  # Complex reasoning

    @property
    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def build_user_prompt(self, context: dict) -> str:
        return USER_PROMPT_TEMPLATE.format(
            error_message=context.get("error_message", "N/A"),
            stack_trace=context.get("stack_trace", "N/A"),
            logs=context.get("logs", "N/A")[:3000],  # Truncate for token limit
            context=context.get("context", "N/A"),
        )

    def validate_output(self, output: dict) -> dict:
        """Validate debug analysis output."""
        confidence = output.get("confidence", 0.0)
        if not isinstance(confidence, (int, float)):
            confidence = 0.0

        fix_suggestions = []
        for fix in output.get("fix_suggestions", []):
            fix_conf = fix.get("confidence", 0.0)
            if not isinstance(fix_conf, (int, float)):
                fix_conf = 0.0
            fix_suggestions.append({
                "description": fix.get("description", ""),
                "code_snippet": fix.get("code_snippet", ""),
                "confidence": max(0.0, min(1.0, float(fix_conf))),
            })

        valid_categories = {"code_bug", "environment", "data", "flaky", "config"}
        category = output.get("category", "code_bug")
        if category not in valid_categories:
            category = "code_bug"

        return {
            "root_cause": output.get("root_cause", "Unable to determine root cause"),
            "confidence": max(0.0, min(1.0, float(confidence))),
            "category": category,
            "fix_suggestions": fix_suggestions,
            "related_components": output.get("related_components", []),
        }
