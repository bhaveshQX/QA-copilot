"""Generator Agent - Creates test cases from requirements."""

import json
import logging
from app.agents.base_agent import BaseAgent
from app.prompts.generator import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from app.config import settings

logger = logging.getLogger(__name__)


class GeneratorAgent(BaseAgent):
    """Generates structured test cases from requirement text."""

    def __init__(self):
        super().__init__()
        self.model = settings.GROQ_MODEL_HEAVY  # Complex reasoning

    @property
    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def build_user_prompt(self, context: dict) -> str:
        return USER_PROMPT_TEMPLATE.format(
            requirement_text=context.get("requirement_text", ""),
            test_types=", ".join(context.get("test_types", ["functional"])),
            max_cases=context.get("max_cases", 10),
            priority_filter=context.get("priority_filter", "all"),
        )

    def validate_output(self, output: dict) -> dict:
        """Validate generator output has required structure."""
        if "test_cases" not in output:
            output = {"test_cases": [], "total_count": 0}

        test_cases = output.get("test_cases", [])
        validated_cases = []

        for i, tc in enumerate(test_cases):
            validated = {
                "id": tc.get("id", f"TC-{i+1:03d}"),
                "title": tc.get("title", "Untitled Test Case"),
                "description": tc.get("description", ""),
                "test_type": tc.get("test_type", "functional"),
                "priority": tc.get("priority", "medium"),
                "preconditions": tc.get("preconditions", ""),
                "steps": [],
                "expected_result": tc.get("expected_result", ""),
                "tags": tc.get("tags", []),
            }

            # Validate steps
            for j, step in enumerate(tc.get("steps", [])):
                validated["steps"].append({
                    "step_number": step.get("step_number", j + 1),
                    "action": step.get("action", ""),
                    "expected_result": step.get("expected_result", ""),
                })

            validated_cases.append(validated)

        return {
            "test_cases": validated_cases,
            "total_count": len(validated_cases),
        }
