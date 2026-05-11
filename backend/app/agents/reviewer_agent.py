"""Reviewer Agent - Deduplicates and improves test cases."""

import json
import logging
from app.agents.base_agent import BaseAgent
from app.prompts.reviewer import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from app.config import settings

logger = logging.getLogger(__name__)


class ReviewerAgent(BaseAgent):
    """Reviews, deduplicates, and improves generated test cases."""

    def __init__(self):
        super().__init__()
        self.model = settings.GROQ_MODEL_HEAVY  # Large payloads need higher TPM limits

    @property
    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def build_user_prompt(self, context: dict) -> str:
        test_cases = context.get("test_cases", [])
        return USER_PROMPT_TEMPLATE.format(
            test_cases_json=json.dumps(test_cases, indent=2),
            requirement_text=context.get("requirement_text", ""),
        )

    def validate_output(self, output: dict) -> dict:
        """Validate reviewer output."""
        reviewed = output.get("reviewed", [])
        removed = output.get("removed", [])

        validated_reviewed = []
        for tc in reviewed:
            validated = {
                "id": tc.get("id", ""),
                "title": tc.get("title", ""),
                "description": tc.get("description", ""),
                "test_type": tc.get("test_type", "functional"),
                "priority": tc.get("priority", "medium"),
                "preconditions": tc.get("preconditions", ""),
                "steps": tc.get("steps", []),
                "expected_result": tc.get("expected_result", ""),
                "tags": tc.get("tags", []),
                "changes": tc.get("changes", []),
            }
            validated_reviewed.append(validated)

        validated_removed = []
        for r in removed:
            validated_removed.append({
                "id": r.get("id", ""),
                "reason": r.get("reason", "Duplicate"),
            })

        return {
            "reviewed": validated_reviewed,
            "removed": validated_removed,
            "improvements_made": output.get("improvements_made", len([r for r in validated_reviewed if r.get("changes")])),
        }
